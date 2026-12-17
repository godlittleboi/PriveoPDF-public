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


def _linked_files(pdf: pikepdf.Pdf) -> set[tuple[int, int]]:
    linked = set()
    for obj in _dictionaries(pdf):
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
    return linked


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
        if (
            pdf.is_encrypted
            or type(index) is not int
            or not 0 <= index < len(pdf.attachments) <= 100
        ):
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
    with pikepdf.open(source, attempt_recovery=False) as pdf:
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 500:
            raise ValueError("source")
        reject_decompression_bombs(pdf)
        report = _audit(pdf)
        if not drop_metadata and not remove and not addition:
            return report
        _reject_signatures(pdf)
        if pdf_syntax_warnings(pdf):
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
        for index in set(remove):
            if report["attachments"][index][1]:
                raise ValueError("linked")
            del pdf.attachments[prior[index]]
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
        if remove and any(
            str(o.get("/F", "")) in {prior[i] for i in remove} and "/EF" in o
            for o in _dictionaries(reopened)
        ):
            raise ValueError("linked")
        return after
