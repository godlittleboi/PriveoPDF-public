"""Explicit structural cleanup of a copy. Content streams remain byte-for-byte intact."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator

import pikepdf

from priveopdf.domain.errors import EncryptedPdfError, PdfModError
from priveopdf.engine.hidden_content import PhotoMetadata
from priveopdf.engine.share_inspection import inspect_open_share


class CleanupRefused(PdfModError):
    technical_code = "cleanup_refused"
    user_message = "Nettoyage incomplet ou non vérifiable. Aucune copie créée."


class AttachmentConsentRequired(PdfModError):
    technical_code = "cleanup_attachments"
    user_message = "Le retrait des pièces jointes doit être confirmé."


class PendingRedaction(PdfModError):
    technical_code = "cleanup_redaction"
    user_message = "Le PDF contient une marque de caviardage non appliquée."


_CATALOG = {
    "/Metadata",
    "/PieceInfo",
    "/Names",
    "/AF",
    "/Collection",
    "/OpenAction",
    "/AA",
    "/AcroForm",
    "/Dests",
    "/Outlines",
    "/Threads",
    "/SpiderInfo",
    "/URI",
    "/PageLabels",
    "/StructTreeRoot",
    "/MarkInfo",
}
_PAGE = {
    "/Metadata",
    "/PieceInfo",
    "/LastModified",
    "/Annots",
    "/AF",
    "/AA",
    "/Thumb",
    "/B",
    "/PresSteps",
    "/StructParents",
    "/Dur",
    "/Trans",
}
_RESIDUES = {
    "/Metadata",
    "/PieceInfo",
    "/Annots",
    "/AcroForm",
    "/OpenAction",
    "/AA",
    "/EF",
    "/EmbeddedFiles",
    "/AF",
    "/JS",
    "/JavaScript",
    "/XFA",
    "/ByteRange",
}
_MAX_NODES = 50_000
_MAX_CONTENT_BYTES = 64 * 1024**2


def _dictionaries(pdf: pikepdf.Pdf) -> Iterator[pikepdf.Object]:
    """Traverse direct and indirect objects without dereferencing stream data."""
    pending = [pdf.trailer]
    seen: set[tuple[int, int]] = set()
    visited = 0
    while pending:
        obj = pending.pop()
        visited += 1
        if not isinstance(obj, (pikepdf.Dictionary, pikepdf.Stream, pikepdf.Array)):
            continue
        if obj.is_indirect:
            if obj.objgen in seen:
                continue
            seen.add(obj.objgen)
        if isinstance(obj, pikepdf.Array):
            children = iter(obj)
        else:
            yield obj
            children = (value for _, value in obj.items())
        for child in children:
            if len(pending) + visited >= _MAX_NODES:
                raise CleanupRefused()
            pending.append(child)


def content_fingerprints(pdf: pikepdf.Pdf) -> tuple[tuple[bytes, ...], ...]:
    """Compare the ordered raw page drawing instructions, including invisible text."""
    remaining = _MAX_CONTENT_BYTES
    pages = []
    for page in pdf.pages:
        contents = page.obj.get("/Contents", pikepdf.Array())
        streams = contents if isinstance(contents, pikepdf.Array) else (contents,)
        fingerprints = []
        for stream in streams:
            if not isinstance(stream, pikepdf.Stream):
                raise CleanupRefused()
            length = stream.get("/Length")
            if type(length) is not int or not 0 <= length <= remaining:
                raise CleanupRefused()
            raw = stream.read_raw_bytes()
            if len(raw) != length:
                raise CleanupRefused()
            remaining -= length
            fingerprints.append(hashlib.sha256(raw).digest())
        pages.append(tuple(fingerprints))
    return tuple(pages)


def _drop(obj: pikepdf.Object, keys: set[str]) -> None:
    for key in keys:
        if key in obj:
            del obj[key]


def clean_structure(pdf: pikepdf.Pdf, size: int, *, remove_attachments: bool) -> None:
    if pdf.is_encrypted or "/Encrypt" in pdf.trailer:
        raise EncryptedPdfError()
    report = inspect_open_share(pdf, size)
    if not report.complete or not report.page_count or report.count("signatures"):
        raise CleanupRefused()
    if report.count("attachments") and not remove_attachments:
        raise AttachmentConsentRequired()
    # A stream can be reachable through multiple references. A file embedded
    # under /EF must also disappear if another dictionary shares that stream.
    removed: set[tuple[int, int]] = set()
    for obj in _dictionaries(pdf):
        for key in ("/Metadata", "/PieceInfo", "/Info"):
            value = obj.get(key)
            if isinstance(value, (pikepdf.Stream, pikepdf.Dictionary)) and value.is_indirect:
                removed.add(value.objgen)
        embedded = obj.get("/EF")
        if isinstance(embedded, pikepdf.Dictionary):
            removed.update(
                stream.objgen for stream in embedded.values() if isinstance(stream, pikepdf.Stream)
            )
        if obj.get("/Subtype") == pikepdf.Name.Redact:
            raise PendingRedaction()
        # Removing layers may reveal hidden material. Leave these documents unchanged.
        if "/OCProperties" in obj or "/OC" in obj:
            raise CleanupRefused()
        if not remove_attachments and (
            "/EF" in obj
            or "/EmbeddedFiles" in obj
            or "/AF" in obj
            or obj.get("/Type") == pikepdf.Name.EmbeddedFile
        ):
            raise AttachmentConsentRequired()
    _drop(pdf.trailer, {"/Info", "/ID"})
    _drop(pdf.Root, _CATALOG)
    for page in pdf.pages:
        _drop(page.obj, _PAGE)
    # Remove metadata from embedded images and form XObjects too, leaving
    # resource dictionaries untouched: their key names can be chosen freely.
    # Only the values of /Properties describe a graphic placed by Adobe software.
    images = PhotoMetadata()
    for obj in _dictionaries(pdf):
        if obj.is_indirect and obj.objgen in removed:
            raise CleanupRefused()
        properties = obj.get("/Properties")
        if isinstance(properties, pikepdf.Dictionary):
            for described in properties.values():
                if isinstance(described, pikepdf.Dictionary):
                    _drop(described, {"/Metadata", "/PieceInfo", "/Title", "/Creator"})
        if isinstance(obj, pikepdf.Stream):
            _drop(obj, {"/Metadata", "/PieceInfo", "/LastModified"})
            try:
                images.check(obj, remove=True)
            except ValueError:
                raise CleanupRefused() from None


def verify_clean_structure(pdf: pikepdf.Pdf) -> None:
    report = inspect_open_share(pdf, 0)
    if (
        not report.complete
        or report.info_state != "absent"
        or report.xmp_state != "absent"
        or any(report.counts)
        or set(pdf.Root.keys()) & _CATALOG
    ):
        raise CleanupRefused()
    for obj in _dictionaries(pdf):
        if set(obj.keys()) & _RESIDUES or obj.get("/Type") in (
            pikepdf.Name.Filespec,
            pikepdf.Name.EmbeddedFile,
            pikepdf.Name.Metadata,
            pikepdf.Name.Annot,
            pikepdf.Name.Action,
        ):
            raise CleanupRefused()
