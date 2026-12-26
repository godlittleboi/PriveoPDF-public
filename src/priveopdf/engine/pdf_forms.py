"""Simple visible AcroForms. The worker alone opens the PDF and writes appearances."""

from __future__ import annotations

import io
from dataclasses import dataclass, replace
from pathlib import Path
from typing import BinaryIO

import pikepdf
from pikepdf import Array, Dictionary, Name

from priveopdf.domain.errors import PdfModError
from priveopdf.domain.form_layout import radio_size, value_size
from priveopdf.domain.forms import (
    MAX_FIELD_TEXT,
    MAX_FIELDS,
    MAX_FORM_PAGES,
    MAX_OPTIONS,
    FormField,
    FormReport,
    drawn_text,
)
from priveopdf.domain.jobs import FormOptions
from priveopdf.domain.watermark_layout import encode_text
from priveopdf.engine.pdf_compression import (
    SignedPdfError,
    _geometry,
    _reject_signatures,
    page_boxes,
    pdf_syntax_warnings,
)
from priveopdf.utils.validation import validate_pdf_inputs

# Two bevels at most around an empty signature place; a handwritten line has many more.
# Any curve counts as handwriting: a frame with round corners is refused by caution.
MAX_FRAME_LINES = 16


class FormUnsupported(PdfModError):
    technical_code = "form_unsupported"
    user_message = "Ce formulaire ne peut pas etre reproduit fidelement."


class FormIntegrity(PdfModError):
    technical_code = "form_integrity"
    user_message = "La verification du formulaire a echoue."


@dataclass(repr=False)
class _Widget:
    field: FormField
    owner: pikepdf.Object
    annotation: pikepdf.Object
    exports: tuple[str, ...] = ()
    on: str = "/Yes"
    flags: int = 0


def _box(page: pikepdf.Page) -> tuple[float, float, float, float]:
    if page.obj.get("/Rotate", 0) or page.obj.get("/UserUnit", 1) != 1:
        raise FormUnsupported()
    (a, b, c, d), (x0, y0, x1, y1) = page_boxes(page)
    x0, y0, x1, y1 = max(a, x0), max(b, y0), min(c, x1), min(d, y1)
    if not (0 < x1 - x0 <= 14400 and 0 < y1 - y0 <= 14400):
        raise FormUnsupported()
    return x0, y0, x1, y1


def _inherited(widget: pikepdf.Object, key: str) -> pikepdf.Object | int | None:
    node = widget
    for _ in range(32):
        value = node.get(key)
        if value is not None:
            return value
        node = node.get("/Parent")
        if not isinstance(node, Dictionary):
            break
    return None


def field_type(widget: pikepdf.Object) -> pikepdf.Object | int | None:
    return _inherited(widget, "/FT")


def _normal_appearance(widget: pikepdf.Object) -> pikepdf.Object | None:
    appearance = widget.get("/AP")
    return appearance.get("/N") if isinstance(appearance, Dictionary) else None


def _has_text(value: object) -> bool:
    return isinstance(value, pikepdf.String) and bool(bytes(value).strip(b"\0\t\n\r \xfe\xff"))


def _shows_answer(appearance: object, *, text: bool = True, strokes: bool = False) -> bool:
    """A field can display text, a picture or a handwritten line that it does not store."""
    shown = "BI ID EI Do" + " Tj TJ ' \"" * text + " c v y l" * strokes
    pending, seen, lines = [appearance], set(), 0
    while pending:
        item = pending.pop()
        if not isinstance(item, pikepdf.Stream) or item.objgen in seen:
            continue
        seen.add(item.objgen)
        if item.get("/Subtype") == Name.Image:
            return True
        resources = item.get("/Resources")
        objects = resources.get("/XObject") if isinstance(resources, Dictionary) else None
        for command in pikepdf.parse_content_stream(item, shown):
            if isinstance(command, pikepdf.ContentStreamInlineImage):
                return True
            operator, operands = str(command.operator), command.operands
            if operator == "Do" and len(operands):
                drawn = objects.get(str(operands[0])) if isinstance(objects, Dictionary) else None
                if not isinstance(drawn, pikepdf.Stream):
                    return True  # A reader may find the name in the resources above.
                pending.append(drawn)
            elif operator in ("c", "v", "y", "l"):
                # Straight lines may be the frame of an empty place.
                lines += 1 if operator == "l" else MAX_FRAME_LINES + 1
                if lines > MAX_FRAME_LINES:
                    return True
            elif any(
                _has_text(part)
                for operand in operands
                for part in (operand if isinstance(operand, Array) else (operand,))
            ):
                return True
    return False


def is_filled(widget: pikepdf.Object) -> bool:
    """True when the widget displays an answer, a picture or a signature mark."""
    kind, value = field_type(widget), _inherited(widget, "/V")
    flags = _inherited(widget, "/Ff")
    flags = flags if isinstance(flags, int) else 0
    appearance = _normal_appearance(widget)
    if kind == Name.Sig:
        # A real signature is refused earlier, or left out by the user's explicit choice.
        contents = value.get("/Contents") if isinstance(value, Dictionary) else None
        real = isinstance(contents, pikepdf.String) and any(bytes(contents))
        return not real and _shows_answer(appearance, strokes=True)
    if kind == Name.Btn:
        if flags & pikepdf.FormFieldFlag.btn_pushbutton:
            return _shows_answer(appearance, text=False)
        return widget.get("/AS", value if isinstance(value, Name) else Name.Off) != Name.Off
    if isinstance(value, pikepdf.Stream) or (isinstance(value, Array) and len(value)):
        return True
    if kind == Name.Ch and not flags & pikepdf.FormFieldFlag.ch_combo:
        # A list box always displays its choices: only a selection is an answer.
        selected = _inherited(widget, "/I")
        return _has_text(value) or (isinstance(selected, Array) and len(selected) > 0)
    return _has_text(value) or _shows_answer(appearance)


def _choices(field: pikepdf.AcroFormField) -> tuple[tuple[str, ...], tuple[str, ...]]:
    options = field.get_inheritable_field_value("/Opt")
    if not isinstance(options, Array) or not 1 <= len(options) <= MAX_OPTIONS:
        raise FormUnsupported()
    exported = []
    labels = []
    for option in options:
        if isinstance(option, Array):
            export, label = option
        else:
            export = label = option
        if not isinstance(label, pikepdf.String) or not isinstance(export, pikepdf.String):
            raise FormUnsupported()
        labels.append(str(label))
        exported.append(str(export))
    if len(set(exported)) != len(exported):
        raise FormUnsupported()
    return tuple(labels), tuple(exported)


def _widget(pdf: pikepdf.Pdf, index: int, obj: pikepdf.Object) -> _Widget:
    field = pdf.acroform.get_field_for_annotation(pikepdf.Annotation(obj))
    owner = obj if "/T" in obj else obj.Parent
    if (
        not obj.is_indirect
        or field.is_null
        or int(obj.get("/F", 0)) & (1 | 2 | 32)
        or obj.get("/MK", {}).get("/R", 0)
        or "/AA" in owner
        or "/A" in obj
        or "/AA" in obj
    ):
        raise FormUnsupported()
    left, bottom, right, top = map(float, obj.Rect)
    x0, y0, x1, y1 = _box(pdf.pages[index])
    if not (x0 <= left < right <= x1 and y0 <= bottom < top <= y1):
        raise FormUnsupported()
    area = (
        index,
        round(left - x0, 4),
        round(y1 - top, 4),
        round(right - left, 4),
        round(top - bottom, 4),
    )
    flags = pikepdf.FormFieldFlag
    if field.is_text or field.is_choice:
        # An answer that `value_as_string` reads as empty would be erased by the copy.
        stored = _inherited(obj, "/V")
        if not _has_text(stored) and is_filled(obj):
            raise FormUnsupported()
    limit = MAX_FIELD_TEXT
    choices: tuple[str, ...] = ()
    exports: tuple[str, ...] = ()
    on = "/Yes"
    if field.is_text:
        if field.flags & (
            flags.tx_password | flags.tx_file_select | flags.tx_rich_text | flags.tx_comb
        ):
            raise FormUnsupported()
        length = field.get_inheritable_field_value("/MaxLen")
        if type(length) is int and length > 0:
            limit = min(limit, length)
        kind = "multiline" if field.flags & flags.tx_multiline else "text"
        value = field.value_as_string
        if kind == "multiline":
            value = value.replace("\r\n", "\n").replace("\r", "\n")
    elif field.is_radio_button:
        normal = obj.get("/AP", {}).get("/N", {})
        states = [str(key) for key in normal if str(key) != "/Off"]
        if (
            len(states) != 1
            or not owner.is_indirect
            or "/Kids" not in owner
            or "/V" in obj
            or field.flags & flags.btn_radios_in_unison
        ):
            raise FormUnsupported()
        on = states[0]
        raw = str(field.value or Name.Off)
        checked = raw == on
        if str(obj.get("/AS", Name.Off)) != (on if checked else "/Off"):
            raise FormUnsupported()
        label = on[1:]
        labels = owner.get("/Opt")
        if labels is not None:
            if not isinstance(labels, Array) or len(labels) != len(owner.Kids):
                raise FormUnsupported()
            option = labels[[kid.objgen for kid in owner.Kids].index(obj.objgen)]
            if not isinstance(option, pikepdf.String):
                raise FormUnsupported()
            label = str(option)
        choices = (label,)
        kind, value = "radio", "1" if checked else "0"
    elif field.is_checkbox:
        normal = obj.get("/AP", {}).get("/N", {})
        states = [str(key) for key in normal if str(key) != "/Off"]
        if len(states) > 1:
            raise FormUnsupported()
        raw = str(field.value or obj.get("/AS", Name.Off))
        on = states[0] if states else raw if raw != "/Off" else "/Yes"
        if raw not in ("/Off", on):
            raise FormUnsupported()
        kind, value = "check", "1" if raw == on else "0"
    elif field.is_choice and not field.flags & (flags.ch_multi_select | flags.ch_edit):
        choices, exports = _choices(field)
        raw = field.value_as_string
        kind, value = "choice", choices[exports.index(raw)] if raw else ""
    else:
        raise FormUnsupported()
    calculation = owner.get("/PriveoCalc", Array())
    if (
        not isinstance(calculation, Array)
        or len(calculation) > MAX_OPTIONS + 1
        or any(not isinstance(s, pikepdf.String) for s in calculation)
    ):
        raise FormUnsupported()
    condition = owner.get("/PriveoRequiredIf")
    if condition is not None and (
        not isinstance(condition, Array)
        or len(condition) != 2
        or any(not isinstance(s, pikepdf.String) for s in condition)
    ):
        raise FormUnsupported()
    model = FormField(
        field.fully_qualified_name,
        kind,
        area,
        value,
        choices,
        limit,
        bool(field.flags & flags.read_only),
        bool(field.flags & flags.required),
        tuple(str(s) for s in calculation),
        tuple(str(s) for s in condition) if condition is not None else (),
    )
    return _Widget(model, owner, obj, exports, on, int(field.flags))


def _catalog_widgets(fields: pikepdf.Array) -> set[tuple[int, int]]:
    # qpdf can enumerate orphaned page widgets as fields. Also walk the
    # actual catalog, before asking qpdf to resolve any inherited values.
    seen = set()
    terminals = set()
    if len(fields) > MAX_FIELDS:
        raise FormUnsupported()
    pending = [(item, 0) for item in fields]
    while pending:
        item, depth = pending.pop()
        if not item.is_indirect or item.objgen in seen or depth > 32 or len(seen) > 32 * MAX_FIELDS:
            raise FormUnsupported()
        seen.add(item.objgen)
        children = item.get("/Kids", ())
        if children:
            if len(children) > MAX_FIELDS or len(pending) + len(children) > MAX_FIELDS:
                raise FormUnsupported()
            pending.extend((child, depth + 1) for child in children)
        elif item.get("/Subtype") == Name.Widget:
            terminals.add(item.objgen)
        else:
            raise FormUnsupported()
    return terminals


def _widgets(pdf: pikepdf.Pdf) -> list[_Widget]:
    form = pdf.Root.get("/AcroForm", {})
    if not 1 <= len(pdf.pages) <= MAX_FORM_PAGES or "/XFA" in form or "/CO" in form:
        raise FormUnsupported()
    fields = form.get("/Fields", Array())
    if not isinstance(fields, Array):
        raise FormUnsupported()
    catalog = _catalog_widgets(fields)
    widgets = []
    for index, page in enumerate(pdf.pages):
        for obj in page.obj.get("/Annots", ()):
            if obj is not None and obj.get("/Subtype") == Name.Widget:
                if len(widgets) >= MAX_FIELDS or obj.objgen not in catalog:
                    raise FormUnsupported()
                catalog.remove(obj.objgen)
                widgets.append(_widget(pdf, index, obj))
    if catalog:
        raise FormUnsupported()
    # A group has one parent value and exactly one on-state per widget.
    for name in {w.field.name for w in widgets if w.field.kind == "radio"}:
        group = [w for w in widgets if w.field.name == name]
        owner = group[0].owner
        if (
            any(w.field.kind != "radio" or w.owner.objgen != owner.objgen for w in group)
            or len({w.on for w in group}) != len(group)
            or sorted(w.annotation.objgen for w in group)
            != sorted(kid.objgen for kid in owner.Kids)
            or str(owner.get("/V", Name.Off)) not in {"/Off", *(w.on for w in group)}
        ):
            raise FormUnsupported()
    # No invisible fields, orphaned widgets or ambiguous names. Never silently
    # drop a field or guess which of several identically named fields to fill.
    if form:
        terminal = [f.obj.objgen for f in pdf.acroform.fields]
        if sorted(terminal) != sorted(widget.annotation.objgen for widget in widgets):
            raise FormUnsupported()
    return widgets


def inspect_forms(path: Path) -> FormReport:
    try:
        validate_pdf_inputs((path,), minimum_count=1)
        with pikepdf.open(path, attempt_recovery=False, suppress_warnings=True) as pdf:
            _reject_signatures(pdf)
            return FormReport(tuple(item.field for item in _widgets(pdf)))
    except SignedPdfError:
        return FormReport(error="signed")
    except (
        PdfModError,
        pikepdf.PdfError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RuntimeError,
    ):
        return FormReport(error="unsupported")
    except OSError:
        return FormReport(error="unavailable")


def _new_widget(pdf: pikepdf.Pdf, item: FormField, groups: dict[str, pikepdf.Object]) -> _Widget:
    index, x, y, w, h = item.area
    if (
        index >= len(pdf.pages)
        or "." in item.name
        or (item.kind not in ("text", "multiline") and item.limit != MAX_FIELD_TEXT)
    ):
        raise FormUnsupported()
    page = pdf.pages[index]
    x0, y0, x1, y1 = _box(page)
    if x + w > x1 - x0 or y + h > y1 - y0:
        raise FormUnsupported()
    annotation = pdf.make_indirect(
        Dictionary(
            Type=Name.Annot,
            Subtype=Name.Widget,
            F=4,
            Rect=Array([x0 + x, y1 - y - h, x0 + x + w, y1 - y]),
            P=page.obj,
        )
    )
    if "/Annots" not in page.obj:
        page.obj.Annots = Array()
    page.obj.Annots.append(annotation)
    if item.kind == "radio":
        owner = groups.get(item.name)
        if owner is None:
            owner = pdf.make_indirect(
                Dictionary(
                    FT=Name.Btn, Ff=1 << 15, T=item.name, Kids=Array(), Opt=Array(), V=Name.Off
                )
            )
            groups[item.name] = owner
            pdf.Root.AcroForm.Fields.append(owner)
        # /Opt uses the widget's zero-based on-state as its export index.
        on = "/" + str(len(owner.Kids))
        annotation.Parent = owner
        owner.Kids.append(annotation)
        owner.Opt.append(pikepdf.String(item.choices[0]))
        return _Widget(item, owner, annotation, on=on)
    annotation.T = item.name
    annotation.FT = Name.Btn if item.kind == "check" else Name.Tx
    if item.kind == "choice":
        annotation.FT = Name.Ch
        annotation.Ff = 1 << 17
        annotation.Opt = Array(item.choices)
    elif item.kind in ("text", "multiline"):
        annotation.MaxLen = item.limit
        if item.kind == "multiline":
            annotation.Ff = 1 << 12
    pdf.Root.AcroForm.Fields.append(annotation)
    return _Widget(item, annotation, annotation, exports=item.choices)


def _circle(x: float, y: float, r: float) -> str:
    # Four cubic arcs approximate the round AcroForm radio marker.
    k = 0.55228475 * r
    return (
        f"{x + r:.4f} {y:.4f} m "
        f"{x + r:.4f} {y + k:.4f} {x + k:.4f} {y + r:.4f} {x:.4f} {y + r:.4f} c "
        f"{x - k:.4f} {y + r:.4f} {x - r:.4f} {y + k:.4f} {x - r:.4f} {y:.4f} c "
        f"{x - r:.4f} {y - k:.4f} {x - k:.4f} {y - r:.4f} {x:.4f} {y - r:.4f} c "
        f"{x + k:.4f} {y - r:.4f} {x + r:.4f} {y - k:.4f} {x + r:.4f} {y:.4f} c h "
    )


def _appearance(item: FormField) -> bytes:
    _, _, _, w, h = item.area
    commands = f"q 1 g 0 G 0.7 w 0.35 0.35 {w - 0.7:.4f} {h - 0.7:.4f} re B 0 g "
    if item.kind == "radio":
        size = radio_size(item)
        center = h / 2 if size else w / 2
        radius = min(w, h) / 2 - 0.5
        commands = (
            f"q 1 g 0 G 0.7 w 0 0 {w:.4f} {h:.4f} re f 0 g " + _circle(center, h / 2, radius) + "S "
        )
        if item.value == "1":
            commands += _circle(center, h / 2, radius * 0.58) + "f "
        if size:
            encoded = encode_text(drawn_text(item.choices[0])).hex()
            offset = (h - size * 0.6) / 2
            commands += f"BT /PF {size:.4f} Tf {h + 2.5:.4f} {offset:.4f} Td <{encoded}> Tj ET "
    elif item.kind == "check":
        if item.value == "1":
            commands += f"1.5 w 2 2 m {w - 2:.4f} {h - 2:.4f} l 2 {h - 2:.4f} m {w - 2:.4f} 2 l S "
    elif item.value:
        try:
            size = value_size(item)
            lines = drawn_text(item.value).split("\n")
            for index, line in enumerate(lines):
                if not line.strip():
                    continue
                encoded = encode_text(line).hex()
                baseline = (
                    h - 1 - size * (1 + 1.25 * index)
                    if item.kind == "multiline"
                    else (h - size * 0.6) / 2
                )
                commands += f"BT /PF {size:.4f} Tf 2.5 {baseline:.4f} Td <{encoded}> Tj ET "
        except ValueError:
            raise FormUnsupported() from None
    return (commands + "Q\n").encode("ascii")


def _standard_font() -> pikepdf.Dictionary:
    return Dictionary(
        Type=Name.Font,
        Subtype=Name.Type1,
        BaseFont=Name("/Helvetica-Bold"),
        Encoding=Name.WinAnsiEncoding,
    )


def form_render_layer(source: BinaryIO, page_index: int) -> bytes:
    """Build a transparent page from matching PriveoPDF appearances only.

    QtPdf skips AcroForm widgets, even with annotations enabled. Never copy
    arbitrary PDF objects into the temporary page or trust the marker alone.
    """
    from priveopdf.engine.share_inspection import _bounded_xmp as bounded_stream_data

    with pikepdf.open(source, attempt_recovery=False, suppress_warnings=True) as pdf:
        if pdf.is_encrypted or not 0 <= page_index < len(pdf.pages) <= MAX_FORM_PAGES:
            return b""
        form = pdf.Root.AcroForm
        if form.get("/NeedAppearances", False) or form.DR.Font.PriveoForm != _standard_font():
            return b""
        page = pdf.pages[page_index]
        annotations = page.obj.get("/Annots", ())
        if not annotations or len(annotations) > 1024:
            return b""
        x0, y0, x1, y1 = _box(page)
        areas = []
        for annotation in annotations:
            if annotation is None or annotation.get("/Subtype") != Name.Widget:
                continue
            if annotation.get("/FT") == Name.Sig:
                continue
            if len(areas) >= MAX_FIELDS:
                return b""
            widget = _widget(pdf, page_index, annotation)
            item = widget.field
            _, x, y, w, h = item.area
            appearance = annotation.AP.N
            if item.kind in ("check", "radio"):
                appearance = appearance[str(annotation.AS)]
            data = _appearance(item)
            if (
                appearance.Subtype != Name.Form
                or "/Matrix" in appearance
                or tuple(map(float, appearance.BBox)) != (0, 0, w, h)
                or _standard_font() != appearance.Resources.Font.PF
                or int(appearance.Length) > 2048
                or bounded_stream_data(appearance) != data
            ):
                return b""
            areas.append(item)
    if not areas:
        return b""
    result = io.BytesIO()
    with pikepdf.Pdf.new() as layer:
        target = layer.add_blank_page(page_size=(x1 - x0, y1 - y0))
        font = layer.make_indirect(_standard_font())
        for item in areas:
            _, x, y, w, h = item.area
            bottom = y1 - y0 - y - h
            target.add_overlay(
                _appearance_stream(layer, item, font),
                pikepdf.Rectangle(x, bottom, x + w, bottom + h),
            )
        layer.save(result)
    return result.getvalue()


def _appearance_stream(pdf: pikepdf.Pdf, item: FormField, font: pikepdf.Object) -> pikepdf.Object:
    _, _, _, w, h = item.area
    return pdf.make_stream(
        _appearance(item),
        Type=Name.XObject,
        Subtype=Name.Form,
        BBox=Array([0, 0, w, h]),
        Resources=Dictionary(Font=Dictionary(PF=font)),
    )


def _write_widget(
    pdf: pikepdf.Pdf, widget: _Widget, item: FormField, font: pikepdf.Object
) -> pikepdf.Object:
    obj, owner = widget.annotation, widget.owner
    if item.required_when:
        owner.PriveoRequiredIf = Array(item.required_when)
    if item.required_when or item.required or item.locked:
        # Materialise the current required bit for readers without live rules.
        # Keep all other flags, including the parent's radio and no-export bits.
        flags = widget.flags or int(owner.get("/Ff", 0))
        owner.Ff = (flags & ~2) | int(item.locked) | (2 if item.required else 0)
    if item.kind in ("text", "multiline") and item.limit < widget.field.limit:
        owner.MaxLen = item.limit
    if item.calculation:
        owner.PriveoCalc = Array(item.calculation)
    current = _appearance_stream(pdf, item, font)
    if item.kind in ("check", "radio"):
        state = Name(widget.on) if item.value == "1" else Name.Off
        obj.AS = state
        if item.kind == "check" or item.value == "1":
            owner.V = state
        alternate = _appearance_stream(
            pdf, replace(item, value="0" if item.value == "1" else "1"), font
        )
        other = Name.Off if item.value == "1" else Name(widget.on)
        obj.AP = Dictionary(N=Dictionary({str(state): current, str(other): alternate}))
    else:
        owner.DA = pikepdf.String("/PriveoForm 0 Tf 0 g")
        if item.kind == "choice":
            if item.value:
                index = item.choices.index(item.value)
                owner.V = pikepdf.String(widget.exports[index])
                owner.I = Array([index])
            else:
                for key in ("/V", "/I"):
                    if key in owner:
                        del owner[key]
        else:
            owner.V = pikepdf.String(item.value)
        obj.AP = Dictionary(N=current)
    return current


@dataclass(repr=False)
class FormVerification:
    geometry: tuple[tuple[object, ...], ...]
    overlays: dict[tuple[int, str], bytes]


def apply_forms(pdf: pikepdf.Pdf, options: FormOptions) -> FormVerification:
    widgets = _widgets(pdf)
    try:
        FormReport(tuple(widget.field for widget in widgets))
    except ValueError:
        raise FormUnsupported() from None
    if len(options.fields) < len(widgets):
        raise FormUnsupported()
    if "/AcroForm" not in pdf.Root:
        pdf.Root.AcroForm = pdf.make_indirect(Dictionary(Fields=Array()))
    form = pdf.Root.AcroForm
    if "/Fields" not in form:
        form.Fields = Array()
    font = pdf.make_indirect(_standard_font())
    # Copy resource dictionaries rather than changing a dictionary shared with a page.
    resources = Dictionary(dict(form.get("/DR", {}).items()))
    fonts = Dictionary(dict(resources.get("/Font", {}).items()))
    fonts.PriveoForm = font
    resources.Font = fonts
    form.DR = resources
    form.NeedAppearances = False
    for widget in widgets:
        item = widget.field
        if (
            item.kind == "radio"
            and item.value == "1"
            and not any(f.name == item.name and f.value == "1" for f in options.fields)
        ):
            # Preserve a selected group, including NoToggleToOff forms.
            raise FormUnsupported()
    overlays = {}
    groups: dict[str, pikepdf.Object] = {}
    original_names = {w.field.name for w in widgets}
    for index, item in enumerate(options.fields):
        if index < len(widgets):
            widget = widgets[index]
            old = widget.field
            # A PDF cannot request an edit to its read-only values. A derived
            # result can only change through a revalidated, unchanged rule.
            if (
                replace(
                    item,
                    value=old.value,
                    limit=old.limit,
                    required=old.required,
                    locked=old.locked,
                    required_when=old.required_when,
                )
                != old
                or (old.locked and not old.calculation and item != old)
                or (old.required_when and item.required_when != old.required_when)
                or (
                    old.required
                    and not old.required_when
                    and (not item.required or item.required_when)
                )
                or item.limit > old.limit
                or (item.kind not in ("text", "multiline") and item.limit != old.limit)
            ):
                raise FormUnsupported()
        else:
            if item.name in original_names:
                raise FormUnsupported()
            widget = _new_widget(pdf, item, groups)
        appearance = _write_widget(pdf, widget, item, font)
        if options.flatten:
            page_index = item.area[0]
            page = pdf.pages[page_index]
            if not any(number == page_index for number, _ in overlays):
                # Not at the top: the watermark reads the photocopy, which reads this module.
                from priveopdf.engine.pdf_watermark import balance_content

                balance_content(pdf, page)
            name = page.add_overlay(appearance, pikepdf.Rectangle(Array(widget.annotation.Rect)))
            overlays[page_index, str(name)] = _appearance(item)
    if options.flatten:
        for page in pdf.pages:
            if "/Annots" in page.obj:
                page.obj.Annots = Array(
                    [o for o in page.obj.Annots if o is None or o.get("/Subtype") != Name.Widget]
                )
        del pdf.Root["/AcroForm"]
    return FormVerification(_geometry(pdf), overlays)


def verify_forms(candidate: Path, options: FormOptions, expected: FormVerification) -> None:
    with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as pdf:
        if pdf_syntax_warnings(pdf) or _geometry(pdf) != expected.geometry:
            raise FormIntegrity()
        widgets = _widgets(pdf)
        if options.flatten:
            if widgets or "/AcroForm" in pdf.Root or len(expected.overlays) != len(options.fields):
                raise FormIntegrity()
            for page_index in {number for number, _ in expected.overlays}:
                page = pdf.pages[page_index]
                drawn = {
                    str(args[0])
                    for args, _ in pikepdf.parse_content_stream(page, operators="Do")
                    if len(args) == 1
                }
                for (number, name), data in expected.overlays.items():
                    if page_index == number and (
                        name not in drawn or page.resources.XObject[name].read_bytes() != data
                    ):
                        raise FormIntegrity()
            return
        actual = {widget.field.identifier: widget for widget in widgets}
        if len(actual) != len(widgets) or len(actual) != len(options.fields):
            raise FormIntegrity()
        for item in options.fields:
            widget = actual.get(item.identifier)
            if widget is None or widget.field != item:
                raise FormIntegrity()
            stream = widget.annotation.AP.N
            if item.kind in ("check", "radio"):
                stream = stream[str(widget.annotation.AS)]
            if stream.read_bytes() != _appearance(item):
                raise FormIntegrity()
