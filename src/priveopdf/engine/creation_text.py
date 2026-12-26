"""Extract simple paragraphs without opening a browser, office suite or external resource."""

from __future__ import annotations

import io
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from xml.parsers import expat

from priveopdf.domain.errors import PdfModError

_MAX_XML = 2 * 1024 * 1024
_MAX_DEPTH = 64


class _InvalidDocument(PdfModError):
    technical_code = "create_invalid_document"
    user_message = "Choisissez un document simple avec des paragraphes de texte."


class _UnreadText(PdfModError):
    """Displayed text sits in an element this reader cannot place: never drop it in silence."""

    technical_code = "create_unread_text"
    user_message = "Une partie du texte de ce document ne peut pas etre reprise."


UNREADABLE = (
    zipfile.BadZipFile,
    RuntimeError,
    ValueError,
    expat.ExpatError,
    zlib.error,
    EOFError,
    LookupError,
)


@contextmanager
def office_package(data: bytes, kind: str) -> Iterator[zipfile.ZipFile]:
    """Read only explicit in-memory members. Never extract to a filesystem."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            members = package.infolist()
            if (
                len(members) > 2048
                or sum(
                    part.file_size for part in members if part.filename.endswith((".xml", ".rels"))
                )
                > 16 * 1024 * 1024
            ):
                raise OverflowError
            names = package.namelist()
            if len(set(names)) != len(names):
                raise _InvalidDocument()
            if kind:
                expected = f"application/vnd.oasis.opendocument.{kind}".encode("ascii")
                if read_member(package, "mimetype", 128) != expected:
                    raise _InvalidDocument()
            elif "[Content_Types].xml" not in names:
                raise _InvalidDocument()
            yield package
    except UNREADABLE:
        raise _InvalidDocument() from None


def read_member(package: zipfile.ZipFile, name: str, maximum: int = _MAX_XML) -> bytes:
    member = package.getinfo(name)
    if member.file_size > maximum:
        raise OverflowError
    if member.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
        raise _InvalidDocument()
    if member.flag_bits & 1:
        raise _InvalidDocument()
    with package.open(member) as source:
        raw = source.read(maximum + 1)
    if len(raw) != member.file_size:
        raise _InvalidDocument()
    return raw
