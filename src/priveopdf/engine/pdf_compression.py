"""Native whole-document compression, called only by the isolated PDF worker."""

from __future__ import annotations

import hashlib
import io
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
from typing import Any, BinaryIO

import pikepdf

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPdfError,
    PdfModError,
    PdfStructureTooComplexError,
    UnsupportedEncryptionError,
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


def unreadable_pdf(error: Exception) -> PdfModError:
    """The reason qpdf refused a file: it only knows passwords, and gives no code but its text."""
    if "unsupported encryption filter" in str(error):
        return UnsupportedEncryptionError()
    return InvalidPdfError()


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


_OBJECT_START = re.compile(rb"\b\d+\s+\d+\s+obj\b")
# A linearized file has a first `startxref 0` near its beginning: not its end.
_FILE_END = re.compile(rb"startxref\s+0*([1-9]\d{0,18})")
# A writer may put no space between `endobj` and `startxref`.
_END_WORD = re.compile(rb"^(?:stream|endstream|endobj|xref|trailer)|startxref$")
_BLOCK_BYTES = 1024 * 1024
_LOST_OBJECT_WARNING = re.compile(
    r"treating stream as empty|not found in file after regenerating"
    r"|\(object \d+ \d+, offset \d+\): .*treating as null"
    r"|at offset \d+: Pages tree includes non-dictionary object"
)
_SHORT_INDEX = re.compile(r"stream data has the wrong size")
_OBJECT_COUNT = re.compile(r"reported number of objects \((\d+)\).*highest object number \((\d+)\)")
# The entry of the trailer or the dictionary it names: damage may spare only one.
_ENCRYPTED = re.compile(rb"/Encrypt\s*(?:<<|\d+\s+\d+\s+R)|/Filter\s*/(?:Standard|Adobe\.PubSec)\b")
_ATTACHED_PDF = re.compile(rb"stream\r?\n%PDF-")


def refuse_lost_content(pdf: pikepdf.Pdf) -> None:
    """Refuse a file that lost objects, such as an interrupted download.

    qpdf opens it by rebuilding the index, or by falling back to the previous
    revision, and a page without its content would be copied as a blank page. A
    wrong address of the index stays accepted, and so do a dangling reference or
    unrelated bytes after the end of a complete file. An index that lists an
    object absent from the file is refused, even when no page uses it. Damage
    inside the content of a page, which stays readable, is not looked for.
    """

    # `get_warnings` empties the list: what reading the objects adds comes after.
    text = "\n".join(str(warning) for warning in pdf.get_warnings())
    missing = _misses_an_object(pdf)
    declared = _declared_page_count(pdf)
    pages = pdf.pages
    # `items` also lists an entry whose object is missing. A page without the entry never had
    # any content: some programs write their blank pages this way.
    entries = [dict(page.obj.items()) for page in pages]
    contents = [entry["/Contents"] for entry in entries if "/Contents" in entry]
    parts = [part for c in contents for part in (c if isinstance(c, pikepdf.Array) else [c])]
    late = "\n".join(str(warning) for warning in pdf.get_warnings())
    # A content may be null, or a dictionary that never was one: only an object missing
    # elsewhere, an index that lists too few objects or one rebuilt after qpdf had read the
    # pages makes them suspect. A size below the highest number, as `pdfunite` writes it, does not.
    rebuilt = "reconstruct cross-reference" in late or _SHORT_INDEX.search(text)
    suspect = (
        missing
        or rebuilt
        or any(int(size) > int(highest) + 1 for size, highest in _OBJECT_COUNT.findall(text))
    )
    blank = (rebuilt and len(contents) < len(pages)) or any(
        not isinstance(part, pikepdf.Stream)
        and (
            suspect
            or not (
                part is None or (isinstance(part, pikepdf.Dictionary) and "/Filter" not in part)
            )
        )
        for part in parts
    )
    text += "\n" + late
    with Path(pdf.filename).open("rb") as stream:
        cut, ended = _objects_after_last_end(stream)
        # Copied without their key, encrypted pages are unreadable. The pages of an
        # attached PDF can take the place of those of the document.
        mixed = (text.strip() and not pdf.is_encrypted and _contains(stream, _ENCRYPTED)) or (
            "reconstruct cross-reference" in text and _contains(stream, _ATTACHED_PDF)
        )
    if (
        mixed
        or (cut and (ended or missing))
        # A block lost before the end of the file.
        or (text.strip() and blank)
        # Without its trailer, nothing tells whether the pages are encrypted.
        or ("/Size" not in pdf.trailer and not ended)
        or (missing and "Pages tree includes non-dictionary object" in text)
        or not len(pages)
        # Damage reads as spaces: the list is shorter, but its pages are still in the file.
        or (
            (
                declared is None
                or declared > len(pages)
                or "more than once in the pages tree" in text
            )
            and len(pages) < sum(_is_page(item) for item in pdf.objects)
        )
        or _LOST_OBJECT_WARNING.search(text)
    ):
        raise InvalidPdfError()


def _declared_page_count(pdf: pikepdf.Pdf) -> int | None:
    """Read `/Count` as written: by default, opening the file already corrects it."""
    with pikepdf.open(pdf.filename, suppress_warnings=True, inherit_page_attributes=False) as raw:
        tree = raw.Root.get("/Pages")
        count = tree.get("/Count") if isinstance(tree, pikepdf.Dictionary) else None
        return count if isinstance(count, int) else None


def _is_page(item: object) -> bool:
    return isinstance(item, pikepdf.Dictionary) and item.get("/Type") == pikepdf.Name.Page


def _misses_an_object(pdf: pikepdf.Pdf) -> bool:
    """Read every object. One numbered above all those the file declares never was in it."""
    last = after = 0
    for item in pdf.objects:
        if item is None:
            after += 1
        elif after:
            return True
        else:
            last = item.objgen[0] if isinstance(item, pikepdf.Object) else last + 1
    return after > 0 and pdf.trailer.get("/Size") != last + 1


def _contains(stream: BinaryIO, pattern: re.Pattern[bytes]) -> bool:
    stream.seek(0)
    tail = b""
    while block := stream.read(1024 * 1024):
        if pattern.search(tail + block):
            return True
        tail = block[-64:]
    return False


class _EndWords(pikepdf.TokenFilter):
    """The words that close an object or a file, as qpdf reads them.

    A word in a string or a comment is not one.
    """

    def __init__(self, data: bytes) -> None:
        super().__init__()
        self.found: list[bytes] = []
        with pikepdf.Pdf.new() as pdf:
            page = pdf.add_blank_page()
            page.Contents = pdf.make_stream(data)
            page.get_filtered_contents(self)

    def handle_token(self, token: pikepdf.Token) -> None:
        if token.type_ == pikepdf.TokenType.word:
            self.found += _END_WORD.findall(token.raw_value)


def _objects_after_last_end(stream: BinaryIO) -> tuple[bool, bool]:
    """Read backwards by blocks: a scan of several GiB must fit in the worker's memory."""
    position, following, objects = stream.seek(0, os.SEEK_END), b"", False
    if not position:
        raise InvalidPdfError()
    while position:
        size = min(position, _BLOCK_BYTES)
        position = stream.seek(position - size)
        # The overlap keeps whole what a block boundary would split.
        block = stream.read(size) + following[:64]
        end = _last_end(stream, position, block)
        objects = objects or _OBJECT_START.search(block, end or 0) is not None
        if end is not None:
            return objects, True
        following = block
    return objects, False


def _last_end(stream: BinaryIO, position: int, block: bytes) -> int | None:
    """Where the last end of a file starts in a block read at `position`, if it holds one.

    `startxref` in a string, a comment or the data of a stream is not an end: qpdf's
    tokenizer tells, from the header of the object before it, looked for up to 1 MiB
    away. A text still passes for an end after a word that closes an object: `endstream`
    in the data of a stream, or the header of an object, then `endobj`. A complete file
    is refused if a string of its last object or trailer never ends and its address is
    wrong too.
    """
    ends = list(_FILE_END.finditer(block))
    if not ends:
        return None
    # Up to 1023 bytes may come before the header, from which qpdf counts the addresses.
    stream.seek(0)
    shift = max(stream.read(1028).find(b"%PDF-"), 0)
    before = min(position, _BLOCK_BYTES)
    stream.seek(position - before)
    data = stream.read(before) + block
    headers = [match.start() for match in _OBJECT_START.finditer(data)]
    refused = -1
    for match in reversed(ends):
        end = before + match.start()
        while headers and headers[-1] > end:
            headers.pop()
        if not headers:
            return match.start()
        header, index = headers[-1], int(match[1]) - position + before
        if header == refused:
            continue
        # An address that leads to the table just before is right, whatever the object holds.
        if any(
            header < start < end and data.startswith(b"xref", start)
            for start in (index, index + shift)
        ):
            return match.start()
        part = data[header : before + match.end(0)]
        words = _EndWords(part).found
        if words[:1] == [b"stream"]:
            words = _EndWords(b"".join(part.rpartition(b"endstream")[1:])).found
        # The object before the end is closed.
        if b"startxref" in words[1:] and words[0] != b"stream":
            return match.start()
        refused = header
    return None


def pdf_syntax_warnings(pdf: pikepdf.Pdf) -> list[str]:
    """qpdf's syntax warnings for `pdf`, minus two notices that are not damage.

    pikepdf 10.18 runs the checks of `qpdf --check`, which also walk /AcroForm.
    A field stored as a direct object is unusual but was accepted before, is
    copied unchanged, and `_reject_signatures` already follows direct fields.
    Acrobat fills the tables for a fast web display differently from qpdf: they
    describe where the pages lie, not what they contain, and no copy keeps them.
    Every other warning still blocks the operation.
    """

    warnings = pdf.check_pdf_syntax()
    display_hints: set[str] = set()
    if warnings and pdf.is_linearized:
        # Every object is read by now: only the table mismatches are reported again.
        pdf.check_linearization(io.StringIO())
        display_hints = {"WARNING: " + warning for warning in pdf.get_warnings()}
    return [
        warning
        for warning in warnings
        if warning not in display_hints and not _DIRECT_FORM_FIELD_WARNING.fullmatch(warning)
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


type _Box = tuple[float, float, float, float]


def page_boxes(page: pikepdf.Page) -> tuple[_Box, _Box]:
    """MediaBox and CropBox as left, bottom, right, top: a PDF names any two opposite corners."""

    def ordered(box: pikepdf.Object) -> _Box:
        x0, y0, x1, y1 = map(float, box)
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    return ordered(page.mediabox), ordered(page.cropbox)


def page_resources(page: pikepdf.Page) -> Any:
    """The resources in force on a page, its own or inherited, without changing it.

    `Page.resources` gives a page that has none of its own an empty dictionary, which
    hides the inherited one. Only `pikepdf.open` copies inherited entries to each page.
    """
    node = page.obj
    for _ in range(64):
        if "/Resources" in node or "/Parent" not in node:
            break
        node = node.Parent
    return node.get("/Resources")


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
    if pdf_syntax_warnings(pdf):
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
            if pdf_syntax_warnings(source):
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


def _has_colour_key(item: object) -> bool:
    return isinstance(item, pikepdf.Stream) and isinstance(item.get("/Mask"), pikepdf.Array)


def _restore_colour_keys(pdf: pikepdf.Pdf, input_file: str) -> None:
    """Put back the images whose transparency is an exact colour: JPEG would shift it.

    qpdf recompresses an image into a new object, set at the same place. Its
    original is still in `pdf`, under the number it has in the source.
    """
    if not any(map(_has_colour_key, pdf.objects)):
        return
    with pikepdf.open(input_file, attempt_recovery=False, suppress_warnings=True) as original:
        pending: list[tuple[Any, pikepdf.Object]] = [
            (page_resources(new), old.resources)
            for new, old in zip(pdf.pages, original.pages, strict=True)
        ]
        seen = set()
        while pending:
            resources, before = pending.pop()
            objects = before.get("/XObject") if isinstance(before, pikepdf.Dictionary) else None
            for name, item in objects.items() if isinstance(objects, pikepdf.Dictionary) else ():
                if not isinstance(item, pikepdf.Stream) or item.objgen in seen:
                    continue
                if _has_colour_key(item):
                    resources.XObject[name] = pdf.get_object(item.objgen)
                elif "/Resources" in item:
                    seen.add(item.objgen)
                    pending.append((pdf.get_object(item.objgen).Resources, item.Resources))


def _drop_shared_resources(pdf: pikepdf.Pdf) -> None:
    """Name on each page the resources that it inherits, and only there.

    Once no page inherits them any more, the copy would still hold every image they
    name, and qpdf would write broken references to these images in a web copy.
    """
    nodes = [
        item
        for item in pdf.objects
        if isinstance(item, pikepdf.Dictionary)
        and item.get("/Type") == pikepdf.Name.Pages
        and "/Resources" in item
    ]
    for node in nodes:
        node.Resources = pdf.make_indirect(node.Resources)  # Named, not copied, on each page.
    for page in pdf.pages if nodes else ():
        resources = page_resources(page)
        if "/Resources" not in page.obj and resources is not None:
            page.obj.Resources = resources
    for node in nodes:
        del node["/Resources"]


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
        # Apart from `source`: checking its display tables would stop qpdf from writing new ones.
        with pikepdf.open(
            input_file,
            attempt_recovery=False,
            suppress_warnings=True,
            inherit_page_attributes=False,
        ) as check:
            warnings = pdf_syntax_warnings(check)
        warnings.extend(f"WARNING: {warning}" for warning in source.get_warnings())
        if native_job.has_warnings or any(
            warning != missing_xref_self_entry for warning in warnings
        ):
            raise CompressionIntegrityError()
        _reject_signatures(source)
        geometry = _geometry(source)
        if not geometry:
            raise InvalidPdfError()
        catalog_keys = set(source.Root.keys())
        try:
            if options.profile == "strong":
                _restore_colour_keys(source, input_file)
            if options.dpi is not None:
                from priveopdf.engine.image_reduction import reduce_images

                reduce_images(source, options)
            if options.linearize or options.dpi is not None:
                _drop_shared_resources(source)
        except (AttributeError, TypeError, ValueError, OSError, IndexError, KeyError):
            raise CompressionIntegrityError() from None
        native_job.write_pdf(source)
    if native_job.has_warnings or native_job.exit_code != 0:
        raise CompressionIntegrityError()
    with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as result:
        if (
            result.is_encrypted
            # Its own display tables must be exact, unlike those of a source.
            or (
                options.linearize
                and not (result.is_linearized and result.check_linearization(io.StringIO()))
            )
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
        except pikepdf.PdfError as exc:
            raise unreadable_pdf(exc) from None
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
