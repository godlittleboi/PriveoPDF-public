"""Native whole-document compression, called only by the isolated PDF worker."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import shutil
import stat
import tempfile
import time
import zlib
from pathlib import Path

import pikepdf

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPdfError,
    PdfModError,
    PdfStructureTooComplexError,
)
from priveopdf.domain.jobs import CompressionMetrics, CompressionOptions, JobRequest, JobResult
from priveopdf.utils.validation import prepare_pdf_output_path, validate_pdf_inputs


class SignedPdfError(PdfModError):
    user_message = "La compression d'un PDF signe numeriquement n'est pas prise en charge."
    technical_code = "compression_signed_pdf"


class CompressionIntegrityError(InvalidPdfError):
    user_message = "La compression n'a pas pu verifier l'integrite du PDF. Aucun fichier cree."
    technical_code = "compression_integrity"


# Decompression bombs (audit 26/10): one Flate stream inflating past 256 MiB,
# or bomb-like streams (over 16 MiB at a ratio above 100:1) totalling 256 MiB.
# Real scans and images stay far below either bound.
_BOMB_STREAM_BYTES = 256 * 1024 * 1024
_BOMB_SUSPECT_BYTES = 16 * 1024 * 1024
_BOMB_SUSPECT_RATIO = 100
_BOMB_INFLATE_CHUNK = 1024 * 1024
# Past this much inflated data the check stops: the job's own limits apply.
_BOMB_CHECK_BUDGET = 2 * 1024 * 1024 * 1024


def _inflated_size(raw: bytes, limit: int) -> int:
    """Bytes `raw` inflates to, counted without keeping them; stops past `limit`."""

    inflater = zlib.decompressobj()
    data, total = raw, 0
    while True:
        chunk = inflater.decompress(data, _BOMB_INFLATE_CHUNK)
        total += len(chunk)
        data = inflater.unconsumed_tail
        if total > limit or (not chunk and not data):
            return total


def reject_decompression_bombs(pdf: pikepdf.Pdf) -> None:
    """Refuse a PDF carrying a decompression bomb before qpdf decodes it.

    qpdf's syntax check decodes every stream: a 300 MB bomb kept the worker busy
    for the whole job delay, then failed with a misleading write error.
    """

    budget = _BOMB_CHECK_BUDGET
    suspect = 0
    for obj in itertools.islice(pdf.objects, 100_001):
        if budget <= 0:
            return
        if not isinstance(obj, pikepdf.Stream):
            continue
        filters = obj.get("/Filter")
        first = filters[0] if isinstance(filters, pikepdf.Array) and len(filters) else filters
        if first != pikepdf.Name.FlateDecode:
            continue
        try:
            raw = obj.read_raw_bytes()
            size = _inflated_size(raw, _BOMB_STREAM_BYTES)
        except (zlib.error, pikepdf.PdfError, ValueError):
            continue  # a damaged stream is the integrity check's business
        budget -= size
        if size > _BOMB_STREAM_BYTES:
            raise PdfStructureTooComplexError()
        if size > _BOMB_SUSPECT_BYTES and size > _BOMB_SUSPECT_RATIO * max(1, len(raw)):
            suspect += size
            if suspect > _BOMB_STREAM_BYTES:
                raise PdfStructureTooComplexError()


_DIRECT_FORM_FIELD_WARNING = re.compile(
    r"WARNING: .*: encountered a direct object as a field or annotation while traversing "
    r"/AcroForm; ignoring field or annotation"
)


def pdf_syntax_warnings(pdf: pikepdf.Pdf) -> list[str]:
    """qpdf's syntax warnings for `pdf`, minus the direct form field notice.

    pikepdf 10.18 runs the checks of `qpdf --check`, which also walk /AcroForm.
    A field stored as a direct object is unusual but was accepted before, is
    copied unchanged, and `_reject_signatures` already follows direct fields.
    Every other warning still blocks the operation.
    """

    return [
        warning
        for warning in pdf.check_pdf_syntax()
        if not _DIRECT_FORM_FIELD_WARNING.fullmatch(warning)
    ]


def _reject_signatures(pdf: pikepdf.Pdf) -> None:
    # Follow only signature-bearing native structures, including direct fields.
    # Bound both indirect objects and direct children; cyclic fields fail closed.
    # F08: never materialise more objects than the bound allows.
    objects = list(itertools.islice(pdf.objects, 100_001))
    if len(objects) > 100_000:
        raise CompressionIntegrityError()
    pending = [(pdf.Root, False), *((obj, False) for obj in objects)]
    seen: set[tuple[tuple[int, int], bool]] = set()
    remaining = 100_000
    while pending:
        remaining -= 1
        if remaining < 0 or len(pending) > 100_000:
            raise CompressionIntegrityError()
        obj, signature_value = pending.pop()
        if not isinstance(obj, pikepdf.Dictionary):
            continue
        if obj.is_indirect:
            key = (obj.objgen, signature_value)
            if key in seen:
                continue
            seen.add(key)
        if (
            signature_value
            or obj.get("/Type") in (pikepdf.Name.Sig, pikepdf.Name.DocTimeStamp)
            or "/ByteRange" in obj
        ):
            contents = obj.get("/Contents")
            if isinstance(contents, pikepdf.String) and any(bytes(contents)):
                raise SignedPdfError()
            # Empty signature fields are allowed; malformed populated values are not.
            if "/ByteRange" in obj:
                raise CompressionIntegrityError()
        for name in ("/AcroForm", "/Perms", "/DocMDP", "/UR", "/UR3", "/V"):
            child = obj.get(name)
            if isinstance(child, pikepdf.Dictionary):
                pending.append((child, name == "/V" and obj.get("/FT") == pikepdf.Name.Sig))
        for name in ("/Fields", "/Kids"):
            children = obj.get(name)
            if isinstance(children, pikepdf.Array):
                if len(children) > remaining:
                    raise CompressionIntegrityError()
                pending.extend((child, False) for child in children)


def has_digital_signature(pdf: pikepdf.Pdf) -> bool:
    """True when `pdf` carries at least one populated digital signature.

    A malformed signature structure is not a signature: the job that follows
    reports it as an integrity failure.
    """

    try:
        _reject_signatures(pdf)
    except SignedPdfError:
        return True
    except CompressionIntegrityError:
        return False
    return False


def strip_signatures(pdf: pikepdf.Pdf) -> int:
    """Remove every digital signature value from `pdf`, for a copy that carries none.

    Signature widgets keep their appearance: a visual signature stays a visual
    signature. Document permissions (`/Perms`) and the validation material
    (`/DSS`: certificates, revocation data, PAdES extensions) depend on the
    removed signatures and go with them. Returns the number of values removed;
    the caller verifies the saved copy with `_reject_signatures`.
    """

    removed = 0
    root = pdf.Root
    for name in ("/Perms", "/DSS"):
        if name in root:
            del root[name]
    extensions = root.get("/Extensions")
    if isinstance(extensions, pikepdf.Dictionary) and "/ESIC" in extensions:
        del extensions["/ESIC"]
        if len(extensions.keys()) == 0:
            del root["/Extensions"]
    pending: list[pikepdf.Object] = []
    acroform = root.get("/AcroForm")
    if isinstance(acroform, pikepdf.Dictionary):
        if "/SigFlags" in acroform:
            del acroform["/SigFlags"]
        pending.append(acroform)
    # A signature widget missing from the field tree still sits in a page.
    for page in pdf.pages:
        annots = page.obj.get("/Annots")
        if isinstance(annots, pikepdf.Array):
            pending.extend(annots)
    seen: set[tuple[int, int]] = set()
    remaining = 100_000
    while pending:
        remaining -= 1
        if remaining < 0:
            raise CompressionIntegrityError()
        obj = pending.pop()
        if not isinstance(obj, pikepdf.Dictionary):
            continue
        if obj.is_indirect:
            if obj.objgen in seen:
                continue
            seen.add(obj.objgen)
        if "/V" in obj and (obj.get("/FT") == pikepdf.Name.Sig or _parent_is_signature(obj)):
            del obj["/V"]
            removed += 1
        for name in ("/Fields", "/Kids"):
            children = obj.get(name)
            if isinstance(children, pikepdf.Array):
                if len(children) > remaining:
                    raise CompressionIntegrityError()
                pending.extend(children)
    return removed


def _parent_is_signature(field: pikepdf.Dictionary) -> bool:
    # A widget inherits `/FT` from its parent field (ISO 32000-1, 12.7.3.1).
    parent = field.get("/Parent")
    for _ in range(32):
        if not isinstance(parent, pikepdf.Dictionary):
            return False
        if "/FT" in parent:
            return parent.get("/FT") == pikepdf.Name.Sig
        parent = parent.get("/Parent")
    return False


def _geometry(pdf: pikepdf.Pdf) -> tuple[tuple[object, ...], ...]:
    return tuple(
        (
            tuple(page.mediabox),
            tuple(page.cropbox),
            # A deferred page walk can leave /Rotate on an ancestor.
            str(page.obj.get("/Rotate", page.rotation)),
            str(page.obj.get("/UserUnit", 1)),
            *(str(page.obj.get(key, "")) for key in ("/TrimBox", "/BleedBox", "/ArtBox")),
            len(page.obj.get("/Annots", [])),
        )
        for page in pdf.pages
    )


_MISSING_XREF_SELF_ENTRY = (
    "xref entry for the xref stream itself is missing - a common error handled correctly "
    "by qpdf and most other applications"
)


class NoIndexDefectError(PdfModError):
    user_message = "Aucun defaut d'index detecte. Aucun fichier cree."
    technical_code = "repair_unneeded"


def _repair_snapshot(pdf: pikepdf.Pdf) -> tuple[object, ...]:
    """Compare all data streams and the sequence of page contents without decoding them."""

    if pdf.is_encrypted or "/Encrypt" in pdf.trailer:
        raise EncryptedPdfError()
    _reject_signatures(pdf)
    if (
        any(key in pdf.Root for key in ("/Perms", "/DSS", "/AcroForm"))
        or any(key in pdf.trailer for key in ("/Prev", "/XRefStm"))
        or not 0 < len(pdf.pages) <= 100_000
        or pdf.Root.Pages.get("/Count") != len(pdf.pages)
    ):
        raise CompressionIntegrityError()
    reject_decompression_bombs(pdf)
    if pdf.check_pdf_syntax():
        raise CompressionIntegrityError()
    # qpdf may renumber objects and rebuild index/object streams. All other
    # streams must match byte for byte, including images, fonts and metadata.
    streams = {}
    for obj in pdf.objects:
        if isinstance(obj, pikepdf.Stream) and obj.get("/Type") not in (
            pikepdf.Name.XRef,
            pikepdf.Name.ObjStm,
        ):
            streams[obj.objgen] = hashlib.sha256(obj.read_raw_bytes()).digest()
    page_streams = []
    remaining = 100_000
    for page in pdf.pages:
        # A malformed file may keep a signature widget outside /AcroForm.
        annotations = page.obj.get("/Annots", pikepdf.Array())
        if not isinstance(annotations, pikepdf.Array) or len(annotations) > remaining:
            raise CompressionIntegrityError()
        remaining -= len(annotations)
        if any(
            not isinstance(item, pikepdf.Dictionary)
            or item.get("/Subtype") == pikepdf.Name.Widget
            or item.get("/FT") == pikepdf.Name.Sig
            for item in annotations
        ):
            raise CompressionIntegrityError()
        contents = page.obj.get("/Contents", pikepdf.Array())
        parts = contents if isinstance(contents, pikepdf.Array) else [contents]
        remaining -= len(parts)
        if remaining < 0 or any(
            not isinstance(part, pikepdf.Stream) or part.objgen not in streams for part in parts
        ):
            raise CompressionIntegrityError()
        page_streams.append(tuple(streams[part.objgen] for part in parts))
    snapshot = set(pdf.Root.keys()), _geometry(pdf), page_streams, sorted(streams.values())
    if pdf.get_warnings():
        raise CompressionIntegrityError()
    return snapshot


def _known_index_fault(input_file: str, warnings: list[str]) -> bool:
    prefix = re.escape(input_file)
    if len(warnings) == 1:
        return warnings[0] == f"{input_file}: {_MISSING_XREF_SELF_ENTRY}" or bool(
            re.fullmatch(
                prefix + r": reported number of objects \([0-9]+\) is not one plus "
                r"the highest object number \([0-9]+\)",
                warnings[0],
            )
        )
    return (
        len(warnings) == 3
        and warnings[0] == f"{input_file}: file is damaged"
        and warnings[2] == f"{input_file}: Attempting to reconstruct cross-reference table"
        and any(
            re.fullmatch(prefix + pattern, warnings[1])
            for pattern in (
                ": can't find startxref",
                r" \(offset [0-9]+\): xref not found",
                r" \(object [0-9]+ [0-9]+, offset [0-9]+\): expected n n obj",
                r" \(xref table, offset [0-9]+\): invalid xref entry \(obj=[0-9]+\)",
            )
        )
    )


def _restore_flat_page_count(pdf: pikepdf.Pdf) -> None:
    # Accept only a single list of distinct page leaves whose parent and sequence agree.
    root = pdf.Root.Pages
    count = len(pdf.pages)
    if root.get("/Count") == count:
        raise NoIndexDefectError()
    kids = root.get("/Kids")
    if not isinstance(kids, pikepdf.Array) or not 0 < count <= 100_000 or len(kids) != count:
        raise CompressionIntegrityError()
    seen = set()
    for leaf, page in zip(kids, pdf.pages, strict=True):
        if (
            not isinstance(leaf, pikepdf.Dictionary)
            or leaf.get("/Type") != pikepdf.Name.Page
            or not leaf.is_indirect
            or leaf.objgen in seen
            or leaf.objgen != page.objgen
            or not isinstance(leaf.get("/Parent"), pikepdf.Dictionary)
            or leaf.Parent.objgen != root.objgen
        ):
            raise CompressionIntegrityError()
        seen.add(leaf.objgen)
    root.Count = count


def _check_recovery_notices(input_file: str, notices: list[str]) -> None:
    """Accept only completed qpdf repairs. Never infer PDF syntax from raw bytes."""
    diagnostic = re.compile(
        re.escape(input_file) + r" \(object ([0-9]+ [0-9]+), offset [0-9]+\): (.*)"
    )
    index = []
    expected: dict[str, str] = {}
    for notice in notices:
        if notice in (
            input_file + ": unable to find trailer dictionary while recovering damaged file",
            input_file + ": Catalog: setting missing or invalid /Type entry to /Catalog",
        ):
            continue
        match = diagnostic.fullmatch(notice)
        if not match:
            index.append(notice)
            continue
        reference, description = match.groups()
        if description in ("stream dictionary lacks /Length key", "expected endstream"):
            if reference in expected:
                raise CompressionIntegrityError()
            expected[reference] = "start"
        elif description == "attempting to recover stream length":
            if expected.get(reference) != "start":
                raise CompressionIntegrityError()
            expected[reference] = "finish"
        elif re.fullmatch(r"recovered stream length: [1-9][0-9]*", description):
            if expected.pop(reference, None) != "finish":
                raise CompressionIntegrityError()
        else:
            index.append(notice)
    if expected or (index and not _known_index_fault(input_file, index)):
        raise CompressionIntegrityError()


def _index_page_nodes(
    pdf: pikepdf.Pdf,
) -> tuple[set[tuple[int, int]], dict[tuple[int, int], set[tuple[int, int]]]]:
    """Index the original back references before changing any page links."""
    nodes: set[tuple[int, int]] = set()
    by_parent: dict[tuple[int, int], set[tuple[int, int]]] = {}
    for obj in pdf.objects:
        if not isinstance(obj, pikepdf.Dictionary):
            continue
        kind = obj.get("/Type")
        if kind in (pikepdf.Name.Page, pikepdf.Name.Pages):
            nodes.add(obj.objgen)
        # Include even untyped objects. They can make a position ambiguous
        # even though they are never eligible to fill it on their own.
        parent = obj.get("/Parent")
        if isinstance(parent, pikepdf.Dictionary) and parent.is_indirect:
            by_parent.setdefault(parent.objgen, set()).add(obj.objgen)
        if kind == pikepdf.Name.Catalog and obj.objgen != pdf.Root.objgen:
            raise CompressionIntegrityError()
        # When the trailer is lost, its encryption pointer can be missing too.
        if (
            "/Encrypt" in obj
            or obj.get("/Filter") in (pikepdf.Name.Standard, pikepdf.Name("/Adobe.PubSec"))
            or ("/O" in obj and "/U" in obj and "/R" in obj)
        ):
            raise EncryptedPdfError()
    return nodes, by_parent


def _recover_page_tree(pdf: pikepdf.Pdf) -> bool:
    """Restore missing pointers only where the original tree proves page order."""
    nodes, by_parent = _index_page_nodes(pdf)
    seen: set[tuple[int, int]] = set()
    leaves: list[tuple[int, int]] = []
    changed = reconnected = recounted = False

    def visit(node: pikepdf.Object, depth: int) -> int:
        nonlocal changed, reconnected, recounted
        if (
            depth > 64
            or len(seen) >= 100_000
            or not isinstance(node, pikepdf.Dictionary)
            or not node.is_indirect
            or node.objgen in seen
            or (not depth and "/Parent" in node)
        ):
            raise CompressionIntegrityError()
        seen.add(node.objgen)
        children = node.get("/Kids")
        if node.get("/Type") is None:
            if "/Subtype" in node or "/FT" in node:
                raise CompressionIntegrityError()
            if isinstance(children, pikepdf.Array) and "/Contents" not in node:
                node.Type = pikepdf.Name.Pages
            elif (
                depth
                and children is None
                and isinstance(node.get("/Contents"), (pikepdf.Stream, pikepdf.Array))
            ):
                node.Type = pikepdf.Name.Page
            else:
                raise CompressionIntegrityError()
            changed = True
        if node.Type == pikepdf.Name.Page and depth and children is None and "/Count" not in node:
            leaves.append(node.objgen)
            return 1
        if (
            node.Type != pikepdf.Name.Pages
            or "/Contents" in node
            or not isinstance(children, pikepdf.Array)
            or not 0 < len(children) <= 100_000
        ):
            raise CompressionIntegrityError()

        # QPDF resolves a broken indirect reference to null. Never infer order
        # from object numbers, and never append a page without an empty slot.
        holes = [i for i, child in enumerate(children) if child is None]
        missing = by_parent.get(node.objgen, set()).difference(
            child.objgen for child in children if isinstance(child, pikepdf.Dictionary)
        )
        if holes or missing:
            if len(holes) != 1 or len(missing) != 1 or not missing.issubset(nodes):
                raise CompressionIntegrityError()
            children[holes[0]] = pdf.get_object(missing.pop())
            reconnected = True
        count = 0
        for child in children:
            if not isinstance(child, pikepdf.Dictionary):
                raise CompressionIntegrityError()
            parent = child.get("/Parent")
            if parent is None:
                child.Parent = node
                changed = True
            elif not isinstance(parent, pikepdf.Dictionary) or parent.objgen != node.objgen:
                raise CompressionIntegrityError()
            count += visit(child, depth + 1)
        if node.get("/Count") != count:
            node.Count = count
            recounted = True
        return count

    visit(pdf.Root.Pages, 0)
    # Repair counts or fill gaps, never both. All original counts must
    # independently corroborate the restored subtree, including its ancestors.
    if (
        (reconnected and recounted)
        or not nodes.issubset(seen)
        or leaves != [page.objgen for page in pdf.pages]
    ):
        raise CompressionIntegrityError()
    return changed or reconnected or recounted


def _recover_structure(source: pikepdf.Pdf, input_file: str, warnings: list[str]) -> None:
    _reject_signatures(source)
    reject_decompression_bombs(source)
    changed = _recover_page_tree(source)
    # qpdf resolves lazy streams as the graph is traversed. Only acknowledge
    # recognized diagnostics before repeating the strict snapshot check.
    warnings.extend(source.get_warnings())
    if not warnings and not changed:
        raise NoIndexDefectError()
    _check_recovery_notices(input_file, warnings)
    if "/Size" not in source.trailer:
        # qpdf can infer a missing catalog pointer from intact objects but
        # cannot write a strict trailer unless the source object range is set.
        source.trailer.Size = 1 + max(
            obj.objgen[0] for obj in source.objects if isinstance(obj, pikepdf.Object)
        )


def _repair_index(input_file: str, candidate: Path, *, recover: bool = False) -> None:
    """Rebuild an index or explicitly attempt guarded structural recovery."""

    if not recover:
        _write_repair(input_file, candidate, recover=False)
        return
    # A file ending exactly after endobj can make qpdf silently omit the
    # last object during reconstruction (including e.g. the last page font).
    # Provide an EOF comment in a private copy. qpdf remains the only parser.
    with tempfile.NamedTemporaryFile(dir=candidate.parent, suffix=".pdf") as scratch:
        with Path(input_file).open("rb") as stream:
            if os.fstat(stream.fileno()).st_size > 128 * 1024**2:
                raise CompressionIntegrityError()
            shutil.copyfileobj(stream, scratch)
        scratch.write(b"\n%%EOF\n")
        scratch.flush()
        _write_repair(scratch.name, candidate, recover=True)


def _write_repair(input_file: str, candidate: Path, *, recover: bool) -> None:
    # Postpone QPDF's page traversal in deep recovery. Its default traversal
    # drops missing child references before we can check their original slots.
    with pikepdf.open(
        input_file,
        attempt_recovery=True,
        suppress_warnings=True,
        inherit_page_attributes=not recover,
    ) as source:
        warnings = source.get_warnings()
        if source.is_encrypted:
            raise EncryptedPdfError()
        if recover:
            _recover_structure(source, input_file, warnings)
        elif not warnings:
            _reject_signatures(source)
            reject_decompression_bombs(source)
            if source.check_pdf_syntax():
                raise CompressionIntegrityError()
            _restore_flat_page_count(source)
        elif not _known_index_fault(input_file, warnings):
            raise CompressionIntegrityError()
        expected = _repair_snapshot(source)
        source.save(
            candidate,
            fix_metadata_version=False,
            compress_streams=False,
            stream_decode_level=pikepdf.StreamDecodeLevel.none,
        )
        if source.get_warnings():
            raise CompressionIntegrityError()
    with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as result:
        if _repair_snapshot(result) != expected:
            raise CompressionIntegrityError()


def _compress_copy(input_file: str, candidate: Path, options: CompressionOptions) -> None:
    config = {
        "inputFile": input_file,
        "outputFile": str(candidate),
        # Empty user password (restrictions only, issue 446): write a plain copy.
        "decrypt": "",
        "compressStreams": "y",
        "recompressFlate": "",
        "compressionLevel": "9",
        "objectStreams": "generate",
        "decodeLevel": "generalized",
        "suppressRecovery": "",
        "noWarn": "",
        "removeUnreferencedResources": "no",
        "keepInlineImages": "",
    }
    if options.profile == "strong":
        config.update(optimizeImages="", jpegQuality=str(options.jpeg_quality))
        if options.large_images_only:
            config["oiMinArea"] = "1000000"
    if options.linearize:
        config["linearize"] = ""
    native_job = pikepdf.Job(json.dumps(config))
    with native_job.create_pdf() as source:
        # qpdf 12.3.2 can read this missing self-entry without recovery.
        # Match the entire native diagnostic, including our own input
        # identifier; every other warning still blocks compression.
        # The candidate below must be completely warning-free.
        missing_xref_self_entry = f"WARNING: {input_file}: {_MISSING_XREF_SELF_ENTRY}"
        reject_decompression_bombs(source)
        if native_job.has_warnings or any(
            warning != missing_xref_self_entry for warning in pdf_syntax_warnings(source)
        ):
            raise CompressionIntegrityError()
        _reject_signatures(source)
        geometry = _geometry(source)
        if not geometry:
            raise InvalidPdfError()
        catalog_keys = set(source.Root.keys())
        if options.dpi is not None:
            from priveopdf.engine.image_reduction import reduce_images

            try:
                reduce_images(source, options)
            except (TypeError, ValueError, OSError, IndexError, KeyError):
                raise CompressionIntegrityError() from None
        native_job.write_pdf(source)
    if native_job.has_warnings or native_job.exit_code != 0:
        raise CompressionIntegrityError()
    with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as result:
        if (
            result.is_encrypted
            # pikepdf also checks linearization hints in check_pdf_syntax.
            or (options.linearize and not result.is_linearized)
            or pdf_syntax_warnings(result)
            or _geometry(result) != geometry
            or not catalog_keys.issubset(result.Root.keys())
        ):
            raise CompressionIntegrityError()


def run_compression_job(job: JobRequest, started: float) -> JobResult:
    """Create a private candidate; ProcessSupervisor owns final publication.

    The supervisor remaps output_path to its own private temporary directory.
    A direct engine caller must likewise supply a private staging destination.
    """
    options = job.require_options(CompressionOptions)
    source_path = job.input_files[0]
    validate_pdf_inputs((source_path,), minimum_count=1)
    candidate = prepare_pdf_output_path(
        options.output_path, job.input_files, allowed_dir=job.output_dir
    )
    # Keep the source inode open while qpdf reads lazily. This qualified Linux
    # path avoids reopening a pathname that another process could replace.
    try:
        fd = os.open(source_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise InputPathError() from None
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise InputPathError()
        repair = options.profile in ("repair", "recover")
        input_file = f"/proc/self/fd/{fd}"
        try:
            if repair:
                _repair_index(input_file, candidate, recover=options.profile == "recover")
            else:
                _compress_copy(input_file, candidate, options)
        except pikepdf.PasswordError:
            raise EncryptedPdfError() from None
        except pikepdf.PdfError:
            raise InvalidPdfError() from None
        after = os.fstat(fd)
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        ):
            raise CompressionIntegrityError()
        sizes = CompressionMetrics(
            before.st_size, candidate.stat().st_size, options.linearize, repair
        )
        export = repair or sizes.linearized or sizes.candidate_bytes < sizes.source_bytes
        if not export:
            candidate.unlink()
        return JobResult(
            success=export,
            output_files=(candidate,) if export else (),
            warnings=(),
            user_message="Copie reparee."
            if repair
            else ("Compression terminee." if export else "Aucune reduction obtenue."),
            technical_detail="" if export else "compression_no_gain",
            duration_ms=int((time.monotonic() - started) * 1000),
            compression=sizes,
        )
    except BaseException:
        candidate.unlink(missing_ok=True)
        raise
    finally:
        os.close(fd)
