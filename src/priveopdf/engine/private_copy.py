"""Explicit local privacy inspection and edits on an unsigned copy."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pikepdf

from priveopdf.engine.hidden_content import page_signals
from priveopdf.engine.pdf_cleanup import _dictionaries, content_fingerprints
from priveopdf.engine.pdf_compression import (
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
)
from priveopdf.engine.pdf_share import without_restrictions


def _document_signals(pdf: pikepdf.Pdf) -> tuple[int, list[str]]:
    findings = set()
    xmp = 0
    if "/Prev" in pdf.trailer:
        findings.add("revisions")
    if "/Info" in pdf.trailer:
        findings.add("doc_info")
    for obj in _dictionaries(pdf):
        xmp += int("/Metadata" in obj)
        keys = set(obj.keys())
        action = obj.get("/S")
        if keys.intersection({"/JS", "/JavaScript", "/OpenAction", "/AA"}) or (
            isinstance(action, pikepdf.Name)
            and str(action)
            in {"/Launch", "/SubmitForm", "/ImportData", "/JavaScript", "/URI", "/GoToR"}
        ):
            findings.add("external_action")
        if keys.intersection({"/ActualText", "/Alt"}):
            findings.add("replacement")
        if "/PieceInfo" in keys:
            findings.add("app_private")
        if "/OCProperties" in keys or "/OC" in keys:
            findings.add("ocg")
        if "/EF" in keys or obj.get("/Type") == pikepdf.Name.EmbeddedFile:
            findings.add("embedded")
        if "/XFA" in keys or (
            keys.intersection({"/FT", "/T", "/Parent"}) and keys.intersection({"/V", "/DV"})
        ):
            findings.add("field_data")
    return xmp, sorted(findings)


def _contents(spec: pikepdf.Object) -> dict[tuple[int, int], pikepdf.Stream]:
    """The embedded files themselves: two entries can give them different names."""
    files = spec.get("/EF")
    if not isinstance(files, pikepdf.Dictionary):
        return {}
    return {
        stream.objgen: stream for stream in files.values() if isinstance(stream, pikepdf.Stream)
    }


def _digest(stream: pikepdf.Stream) -> bytes:
    try:
        content = stream.read_bytes()
    except pikepdf.PdfError:  # A filter that qpdf does not decode.
        content = stream.read_raw_bytes()
    return hashlib.sha256(content).digest()


def _linked_files(pdf: pikepdf.Pdf) -> set[tuple[int, int]]:
    listed = {spec.obj.objgen: set(_contents(spec.obj)) for spec in pdf.attachments.values()}
    linked = set()
    elsewhere = set()
    for obj in _dictionaries(pdf):
        if obj.objgen not in listed:
            elsewhere.update(_contents(obj))
        for entry in obj.get("/AF", []):
            if (
                obj.objgen != pdf.Root.objgen
                or str(entry.get("/AFRelationship", "")) != "/Unspecified"
                or str(entry.get("/F", "")).lower().endswith(".xml")
            ):
                linked.add(entry.objgen)
        fs = obj.get("/FS")
        if isinstance(fs, pikepdf.Dictionary):
            linked.add(fs.objgen)
    return linked | {spec for spec, contents in listed.items() if contents & elsewhere}


def _display(name: str) -> str:
    return "".join(c if c.isprintable() else "�" for c in name)[:180]


def _audit(pdf: pikepdf.Pdf) -> dict:
    if len(pdf.attachments) > 100:
        raise ValueError("limit")
    items = []
    associated = _linked_files(pdf)
    for key in pdf.attachments:
        spec = pdf.attachments[key]
        items.append([_display(key), spec.obj.objgen in associated])
    xmp, document = _document_signals(pdf)
    signals = page_signals(pdf)
    return {
        "attachments": items,
        "xmp": xmp,
        "hidden": signals.pop("hidden", []),
        "signals": signals,
        "document": document,
        "pages": len(pdf.pages),
    }


def _fingerprint(pdf: pikepdf.Pdf):
    return tuple(
        tuple(
            hashlib.sha256(stream.read_bytes()).digest()
            for stream in (list(content) if isinstance(content, pikepdf.Array) else [content])
        )
        for page in pdf.pages
        for content in [page.obj.get("/Contents", pikepdf.Array())]
    )


def extract_attachment(source: Path, target: Path, index: int) -> dict:
    with pikepdf.open(source, attempt_recovery=False) as pdf:
        if type(index) is not int or not 0 <= index < len(pdf.attachments) <= 100:
            raise ValueError("selection")
        spec = pdf.attachments[list(pdf.attachments)[index]]
        content = spec.get_file().read_bytes()
        if not 0 < len(content) <= 16 * 1024**2:
            raise ValueError("limit")
        with target.open("xb") as stream:
            stream.write(content)
        return {"done": True}


def privacy(
    source: Path, target: Path, drop_metadata: bool, remove: list[int], addition: Path | None = None
) -> dict:
    with (
        pikepdf.open(source, attempt_recovery=False) as opened,
        without_restrictions(opened, target.parent) as pdf,
    ):
        if not 1 <= len(pdf.pages) <= 500:
            raise ValueError("source")
        reject_decompression_bombs(pdf)
        report = _audit(pdf)
        if "/Prev" in opened.trailer:  # The decrypted copy no longer says so.
            report["document"] = sorted({*report["document"], "revisions"})
        if not drop_metadata and not remove and not addition:
            return report
        _reject_signatures(pdf)
        if pdf_syntax_warnings(opened):
            raise ValueError("source")
        content_fingerprints(pdf)
        initial = _fingerprint(pdf)
        if drop_metadata:
            for obj in _dictionaries(pdf):
                if "/Metadata" in obj:
                    del obj["/Metadata"]
        prior = list(pdf.attachments)
        if any(type(index) is not int or not 0 <= index < len(prior) for index in remove):
            raise ValueError("selection")
        # PDF/A-3 invoices and annotation attachments can have independent references.
        if any(report["attachments"][index][1] for index in remove):
            raise ValueError("linked")
        selected = {prior[index] for index in remove}
        removed = {
            objgen: _digest(stream)
            for key in selected
            for objgen, stream in _contents(pdf.attachments[key].obj).items()
        }
        # The list can give an entry another name than its file.
        names = selected | {
            str(pdf.attachments[key].obj.get(name, key))
            for key in selected
            for name in ("/F", "/UF")
        }
        for key in selected:
            del pdf.attachments[key]
        # What was asked is gone, nothing else: an entry kept can hold the same file.
        if set(pdf.attachments) != set(prior) - selected or any(
            obj.objgen in removed for obj in _dictionaries(pdf)
        ):
            raise ValueError("linked")
        payload = b""
        if addition:
            if (
                addition.suffix.lower() not in {".jpg", ".jpeg", ".png", ".txt", ".pdf"}
                or addition.name != _display(addition.name)
                or addition.name in prior
                or len(pdf.attachments) >= 100
                or not 0 < addition.stat().st_size <= 2 * 1024**2
            ):
                raise ValueError("limit")
            payload = addition.read_bytes()
            pdf.attachments[addition.name] = payload
        expected = set(pdf.attachments)
        pdf.save(target, fix_metadata_version=False, compress_streams=False)
    with pikepdf.open(target, attempt_recovery=False) as reopened:
        if (
            reopened.is_encrypted
            or pdf_syntax_warnings(reopened)
            or initial != _fingerprint(reopened)
        ):
            raise ValueError("verify")
        after = _audit(reopened)
        if set(reopened.attachments) != expected or (drop_metadata and after["xmp"]):
            raise ValueError("verify")
        if addition and reopened.attachments[addition.name].get_file().read_bytes() != payload:
            raise ValueError("verify")
        # Another version of a removed file may keep its name, and a second copy may have
        # another name or none. Only a file still in the list is visible to the user.
        listed = {item for spec in reopened.attachments.values() for item in _contents(spec.obj)}
        if remove and any(
            objgen not in listed
            and (
                not names.isdisjoint(str(obj.get(name, "")) for name in ("/F", "/UF"))
                or _digest(stream) in removed.values()
            )
            for obj in _dictionaries(reopened)
            for objgen, stream in _contents(obj).items()
        ):
            raise ValueError("linked")
        return after
