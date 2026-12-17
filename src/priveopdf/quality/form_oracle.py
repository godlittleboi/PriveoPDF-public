"""Check corpus AcroForm copies independently, without persisting any field values."""

from __future__ import annotations

import io
from collections import Counter
from pathlib import Path

import pikepdf

from priveopdf.domain.forms import FormField
from priveopdf.quality.pdf_oracles import (
    OracleStatus,
    StructuralOracleResult,
    _close_qt_documents,
    _image_difference,
    _load_qt_document,
    _page_snapshot,
    _qt_page_text_signature,
    _QtPageUnavailableError,
    _reachable_widget_count,
    _render_qt_page,
    _render_size,
    _semantic_failure,
)


def _widget(pdf: pikepdf.Pdf, obj: pikepdf.Object) -> tuple[object, ...]:
    field = pdf.acroform.get_field_for_annotation(pikepdf.Annotation(obj))
    if field.is_null:
        raise ValueError("orphaned widget")
    if field.is_checkbox or field.is_radio_button:
        value = str(field.value or pikepdf.Name.Off)
    else:
        value = field.value_as_string
    return (
        field.fully_qualified_name,
        str(field.field_type),
        int(field.flags),
        value,
        tuple(obj.Rect),
        int(obj.get("/F", 0)),
    )


def _check_structure(source: pikepdf.Pdf, output: pikepdf.Pdf, probe: FormField) -> pikepdf.Object:
    if (
        len(source.pages) != len(output.pages)
        or output.is_encrypted
        or "/AcroForm" not in output.Root
    ):
        raise ValueError
    seen = Counter()
    for index, (before, after) in enumerate(zip(source.pages, output.pages, strict=True)):
        a, b = _page_snapshot(before), _page_snapshot(after)
        if (a.boxes, a.rotation, a.user_unit, a.content_sha256) != (
            b.boxes,
            b.rotation,
            b.user_unit,
            b.content_sha256,
        ):
            raise ValueError
        if [item for item in a.annotation_signature if item[0] != "/Widget"] != [
            item for item in b.annotation_signature if item[0] != "/Widget"
        ]:
            raise ValueError
        old = [o for o in before.get("/Annots", ()) if o.get("/Subtype") == pikepdf.Name.Widget]
        new = [o for o in after.get("/Annots", ()) if o.get("/Subtype") == pikepdf.Name.Widget]
        seen.update(o.objgen for o in new)
        if index == 0:
            new.pop()
        if [_widget(source, o) for o in old] != [_widget(output, o) for o in new]:
            raise ValueError
    if (
        seen != Counter(f.obj.objgen for f in output.acroform.fields)
        or _reachable_widget_count(output.Root.AcroForm.Fields) != seen.total()
    ):
        raise ValueError
    page = output.pages[0]
    marker = page.Annots[-1]
    x0 = max(float(page.cropbox[0]), float(page.mediabox[0]))
    y1 = min(float(page.cropbox[3]), float(page.mediabox[3]))
    _, x, y, w, h = probe.area
    expected = (x0 + x, y1 - y - h, x0 + x + w, y1 - y)
    if (
        pikepdf.Name.Tx != marker.FT
        or marker.Subtype != pikepdf.Name.Widget
        or str(marker.T) != probe.name
        or str(marker.V) != probe.value
        or marker.F != 4
        or marker.P.objgen != page.obj.objgen
        or any(
            abs(float(v) - target) > 0.001 for v, target in zip(marker.Rect, expected, strict=True)
        )
        or output.Root.AcroForm.get("/NeedAppearances", False)
    ):
        raise ValueError
    appearance = marker.AP.N
    if (
        appearance.Subtype != pikepdf.Name.Form
        or tuple(appearance.BBox) != (0, 0, w, h)
        or [str(args[0]) for args, _ in pikepdf.parse_content_stream(appearance, operators="Tj")]
        != [probe.value]
    ):
        raise ValueError
    return appearance


def _visible_probe(appearance: pikepdf.Object, probe: FormField) -> bool:
    """QtPdf omits interactive widgets. Render the new appearance on its own page."""
    from PySide6.QtCore import QBuffer, QIODevice, QSize
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtWidgets import QApplication

    data = io.BytesIO()
    width, height = probe.area[3:]
    with pikepdf.Pdf.new() as pdf:
        page = pdf.add_blank_page(page_size=(width, height))
        page.add_overlay(pdf.copy_foreign(appearance))
        pdf.save(data)
    buffer = QBuffer()
    buffer.setData(data.getvalue())
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QPdfDocument()
    try:
        reader.load(buffer)
        QApplication.processEvents()
        if reader.pageCount() != 1 or reader.getAllText(0).text().strip() != probe.value:
            return False
        size = QSize(round(4 * width), round(4 * height))
        with _render_qt_page(reader, 0, size, 0) as image:
            # Ignore the border. A white, missing or completely black field fails.
            interior = image.crop((8, 8, image.width - 8, image.height - 8)).convert("L")
            pixels = interior.histogram()
            return (
                sum(pixels[:96]) > 40 and sum(pixels[225:]) > interior.width * interior.height // 2
            )
    finally:
        reader.close()
        buffer.close()


def validate_form_output(
    source_path: Path, output_path: Path, probe: FormField, *, render_visual: bool = True
) -> StructuralOracleResult:
    """A new live, legible field with old widgets, native text and all pages preserved."""
    documents = []
    checked = 0
    try:
        with pikepdf.open(source_path) as source, pikepdf.open(output_path) as output:
            appearance = _check_structure(source, output, probe)
            count = len(output.pages)
            if not render_visual:
                return StructuralOracleResult(OracleStatus.OK, OracleStatus.NOT_APPLICABLE, count)
            documents = [_load_qt_document(source_path), _load_qt_document(output_path)]
            before, after = documents
            if before is None or after is None:
                raise ValueError
            if not _visible_probe(appearance, probe):
                return StructuralOracleResult(
                    OracleStatus.OK,
                    OracleStatus.MISMATCH,
                    count,
                    failure_code="form_appearance",
                    detail="field text is not visible",
                )
            max_mae = max_changed = 0.0
            for index in range(count):
                if _qt_page_text_signature(before, index) != _qt_page_text_signature(after, index):
                    raise ValueError
                size = _render_size(before, index)
                with (
                    _render_qt_page(before, index, size, 0) as left,
                    _render_qt_page(after, index, size, 0) as right,
                ):
                    difference = _image_difference(left, right)
                if difference is None:
                    return StructuralOracleResult(
                        OracleStatus.OK,
                        OracleStatus.MISMATCH,
                        count,
                        checked,
                        failure_code="form_page",
                        detail="source page changed",
                    )
                max_mae, max_changed = max(max_mae, difference[0]), max(max_changed, difference[1])
                checked += 1
            return StructuralOracleResult(
                OracleStatus.OK,
                OracleStatus.OK,
                count,
                checked,
                checked,
                visual_max_normalized_mae=max_mae,
                visual_max_changed_fraction=max_changed,
            )
    except (
        pikepdf.PdfError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OSError,
        _QtPageUnavailableError,
    ):
        return _semantic_failure(
            "form_verification", "fields or page content did not verify", checked
        )
    finally:
        _close_qt_documents(documents)
