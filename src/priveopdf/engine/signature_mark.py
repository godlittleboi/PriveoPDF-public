"""Standard, printable signature widget with a bounded appearance stream."""

from __future__ import annotations

import re
from contextlib import suppress
from typing import TYPE_CHECKING, BinaryIO

import pikepdf

from priveopdf.domain.errors import PdfModError
from priveopdf.domain.signature_layout import HEIGHT, WIDTH, signature_rect
from priveopdf.engine.pdf_watermark import _rotation, page_box

if TYPE_CHECKING:
    from datetime import datetime

    from cryptography import x509
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter

type Box = tuple[int, int, int, int]
_MATRICES = (
    "1 0 0 1 0 0",
    f"0 1 -1 0 {HEIGHT} 0",
    f"-1 0 0 -1 {WIDTH} {HEIGHT}",
    f"0 -1 1 0 0 {WIDTH}",
)


def field_box(pdf: pikepdf.Pdf, number: int, position: str) -> tuple[Box, int]:
    try:
        page = pdf.pages[number - 1]
        if page.obj.get("/UserUnit", 1) != 1 or "/XFA" in pdf.Root.get("/AcroForm", {}):
            raise ValueError
        # An incremental writer can append to a shared annotation array.
        # Refuse ambiguous placement rather than mark several pages.
        annotations = page.obj.get("/Annots")
        if annotations is not None:
            if not isinstance(annotations, pikepdf.Array) or len(annotations) >= 1024:
                raise ValueError
            if annotations.is_indirect:
                for index, other in enumerate(pdf.pages, 1):
                    if index == number:
                        continue
                    items = other.obj.get("/Annots")
                    if isinstance(items, pikepdf.Array) and items.objgen == annotations.objgen:
                        raise ValueError
        x0, y0, x1, y1 = page_box(page)
        turn = _rotation(page) // 90
        width, height = x1 - x0, y1 - y0
        if turn % 2:
            width, height = height, width
        x, y, w, h = signature_rect(width, height, position)
        # Transform the displayed rectangle back into unrotated PDF user space.
        left, bottom = (
            (x0 + x, y1 - y - h),
            (x0 + y, y0 + x),
            (x1 - x - w, y0 + y),
            (x1 - y - h, y1 - x - w),
        )[turn]
        if turn % 2:
            w, h = h, w
        a, b = round(left), round(bottom)
        return (a, b, a + w, b + h), turn
    except (IndexError, ValueError, TypeError, OverflowError, PdfModError, pikepdf.PdfError):
        raise PdfModError(technical_detail="signature_placement") from None


def _name(cert: x509.Certificate) -> str:
    from cryptography import x509

    names = cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    if len(names) == 1:
        name = str(names[0].value).strip()
        if name and name.isprintable():
            try:
                name.encode("cp1252")
            except UnicodeEncodeError:
                pass
            else:
                return "CN " + (name if len(name) <= 30 else name[:27] + "...")
    return "X.509"


def _appearance(turn: int, lines: tuple[str, str, str]) -> bytes:
    # Hex strings ensure that even punctuation in certificate names can never
    # be parsed as PDF operators. Courier at 10 pt fits 33 WinAnsi characters.
    header = (
        f"q {_MATRICES[turn]} cm 1 g 0 0 {WIDTH} {HEIGHT} re f "
        f"0 G 1 w 0.5 0.5 {WIDTH - 1} {HEIGHT - 1} re S 0 g BT /CS 10 Tf 8 39 Td 15 TL\n"
    )
    text = "\n".join(f"<{line.encode('cp1252').hex()}> Tj T*" for line in lines)
    return (header + text + "\nET Q\n").encode("ascii")


def apply_mark(
    writer: IncrementalPdfFileWriter,
    widget,
    turn: int,
    cert: x509.Certificate,
    timestamp: datetime,
    pades: bool,
) -> None:
    from cryptography.hazmat.primitives import hashes
    from pyhanko.pdf_utils.generic import (
        ArrayObject,
        DictionaryObject,
        NumberObject,
        StreamObject,
        pdf_name,
    )

    profile = "PAdES-B-B" if pades else "CMS"
    digest = cert.fingerprint(hashes.SHA256()).hex()[:16].upper()
    lines = (_name(cert), f"{profile} SHA256 {digest}", timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"))
    font = DictionaryObject(
        {
            pdf_name("/Type"): pdf_name("/Font"),
            pdf_name("/Subtype"): pdf_name("/Type1"),
            pdf_name("/BaseFont"): pdf_name("/Courier"),
            pdf_name("/Encoding"): pdf_name("/WinAnsiEncoding"),
        }
    )
    resources = DictionaryObject({pdf_name("/Font"): DictionaryObject({pdf_name("/CS"): font})})
    w, h = (HEIGHT, WIDTH) if turn % 2 else (WIDTH, HEIGHT)
    stream = StreamObject(
        {
            pdf_name("/Type"): pdf_name("/XObject"),
            pdf_name("/Subtype"): pdf_name("/Form"),
            pdf_name("/BBox"): ArrayObject(map(NumberObject, (0, 0, w, h))),
            pdf_name("/Resources"): resources,
        },
        stream_data=_appearance(turn, lines),
    )
    widget[pdf_name("/AP")] = DictionaryObject({pdf_name("/N"): writer.add_object(stream)})
    writer.update_container(widget)


def known_mark(widget: pikepdf.Object, turn: int) -> bytes:
    """Only re-create our fixed drawing, never carry arbitrary PDF data into Qt."""
    from priveopdf.engine.share_inspection import _bounded_xmp as bounded_stream_data

    normal = widget.AP.N
    w, h = (HEIGHT, WIDTH) if turn % 2 else (WIDTH, HEIGHT)
    if (
        widget.get("/FT") != "/Sig"
        or widget.get("/Subtype") != "/Widget"
        or not re.fullmatch(r"Priveo_[0-9a-f]{32}", str(widget.T))
        or int(widget.F) & (1 | 2 | 32)
        or normal.Subtype != "/Form"
        or "/Matrix" in normal
        or tuple(normal.BBox) != (0, 0, w, h)
        or int(normal.Length) > 1024
        or pikepdf.Dictionary(
            Type=pikepdf.Name.Font,
            Subtype=pikepdf.Name.Type1,
            BaseFont=pikepdf.Name.Courier,
            Encoding=pikepdf.Name.WinAnsiEncoding,
        )
        != normal.Resources.Font.CS
    ):
        raise ValueError("unknown signature mark")
    raw = bounded_stream_data(normal)
    name, profile, date = (
        bytes.fromhex(item.decode("ascii")).decode("cp1252")
        for item in re.findall(rb"<([a-f0-9]{2,66})> Tj", raw)
    )
    if not (
        (name == "X.509" or name.startswith("CN "))
        and name.isprintable()
        and re.fullmatch(r"(?:PAdES-B-B|CMS) SHA256 [0-9A-F]{16}", profile)
        and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} UTC", date)
    ):
        raise ValueError("unsupported signature label")
    rebuilt = _appearance(turn, (name, profile, date))
    if raw != rebuilt:
        raise ValueError("unknown signature appearance")
    return rebuilt


def _page_mark(page: pikepdf.Page) -> tuple[pikepdf.Object, bytes] | None:
    """The only signature widget the reader can show on this page, with its drawing."""
    annotations = page.obj.get("/Annots", ())
    if not annotations or len(annotations) > 1024:
        return None
    widget = annotations[-1]
    if widget.get("/FT") != "/Sig" or widget.P.objgen != page.obj.objgen:
        return None
    turn = _rotation(page) // 90
    raw = known_mark(widget, turn)
    x0, y0, x1, y1 = page_box(page)
    x, y, r, t = map(float, widget.Rect)
    w, h = (HEIGHT, WIDTH) if turn % 2 else (WIDTH, HEIGHT)
    if not (x0 <= x < r <= x1 and y0 <= y < t <= y1 and r - x == w and t - y == h):
        return None
    return widget, raw


def marked_pages(pdf: pikepdf.Pdf) -> list[pikepdf.Page]:
    """Pages whose last annotation is a mark that the reader shows. It shows no other mark."""
    pages = []
    for page in pdf.pages:
        with suppress(AttributeError, KeyError, TypeError, ValueError, pikepdf.PdfError):
            if _page_mark(page) is not None:
                pages.append(page)
    return pages


def mark_render_layer(source: BinaryIO, page_index: int) -> bytes:
    """QtPdf skips widgets. Render only a reconstructed known mark on a blank page."""
    import io

    from pikepdf import Dictionary, Name

    with pikepdf.open(source, attempt_recovery=False, suppress_warnings=True) as pdf:
        if pdf.is_encrypted or not 0 <= page_index < len(pdf.pages):
            return b""
        page = pdf.pages[page_index]
        mark = _page_mark(page)
        if mark is None:
            return b""
        widget, raw = mark
        turn = _rotation(page) // 90
        x0, y0, x1, y1 = page_box(page)
        x, y = map(float, list(widget.Rect)[:2])
    output = io.BytesIO()
    with pikepdf.Pdf.new() as layer:
        target = layer.add_blank_page(page_size=(x1 - x0, y1 - y0))
        target.obj.Rotate = 90 * turn
        font = Dictionary(
            Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Courier, Encoding=Name.WinAnsiEncoding
        )
        target.obj.Resources = Dictionary(Font=Dictionary(CS=font))
        translation = f"1 0 0 1 {x - x0:.4f} {y - y0:.4f} cm\n".encode("ascii")
        target.obj.Contents = layer.make_stream(translation + raw)
        layer.save(output)
    return output.getvalue()
