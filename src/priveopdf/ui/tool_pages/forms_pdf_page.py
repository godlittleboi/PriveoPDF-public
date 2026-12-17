"""Fill and draw simple AcroForm fields on the isolated viewer (ED17/ED18)."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QKeySequence, QMouseEvent, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.domain.form_layout import create_fields, radio_size, value_size
from priveopdf.domain.forms import (
    FORM_OPERATIONS,
    MAX_FIELD_TEXT,
    MAX_FIELDS,
    MAX_OPTIONS,
    FormField,
    FormReport,
    calculated_value,
    condition_choices,
    empty_required,
    form_selections,
    form_values,
    missing_required,
    validate_fields,
)
from priveopdf.domain.jobs import JobResult, OperationType
from priveopdf.ui.components import IconButton, SecondaryButton, job_result_message
from priveopdf.ui.components.cards import _current_tokens
from priveopdf.ui.components.viewer_tools import (
    PageOverlay,
    RedactionOverlay,
    RedactionTool,
    ViewerTool,
)
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.viewer_tool_page import ViewerToolPage
from priveopdf.workers.document_inspection_runner import QtDocumentInspectionRunner


class _FieldOverlay(PageOverlay):
    """Cover the original widget with the same black-on-white style as the output."""

    def __init__(self) -> None:
        super().__init__()
        self.fields: list[FormField] = []
        self.values: list[str] = []
        self.selected = -1

    def paint(self, painter: QPainter, page: int, rect: QRectF, zoom: float) -> None:
        for index, field in enumerate(self.fields):
            number, x, y, w, h = field.area
            if number != page:
                continue
            box = QRectF(rect.x() + x * zoom, rect.y() + y * zoom, w * zoom, h * zoom)
            painter.save()
            painter.fillRect(box, Qt.GlobalColor.white)
            painter.setPen(QPen(Qt.GlobalColor.black, max(1.0, zoom * 0.7)))
            if field.kind == "radio":
                radius = max(1, (min(w, h) / 2 - 0.5) * zoom)
                size = radio_size(field)
                center = box.center()
                if size:
                    center.setX(box.left() + box.height() / 2)
                    font = painter.font()
                    font.setBold(True)
                    font.setPixelSize(max(1, round(size * zoom)))
                    painter.setFont(font)
                    painter.drawText(
                        box.adjusted((h + 2.5) * zoom, 0, 0, 0),
                        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                        field.choices[0],
                    )
                painter.drawEllipse(center, radius, radius)
                if self.values[index] == "1":
                    painter.setBrush(Qt.GlobalColor.black)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawEllipse(center, radius * 0.58, radius * 0.58)
                    painter.setBrush(Qt.BrushStyle.NoBrush)
            else:
                painter.drawRect(box)
            if self.selected == index:
                painter.setPen(QPen(QColor(_current_tokens().color_focus_primary), 2))
                painter.drawRect(box.adjusted(-2, -2, 2, 2))
            painter.setClipRect(box, Qt.ClipOperation.IntersectClip)
            painter.setPen(QPen(Qt.GlobalColor.black, max(1.0, 1.5 * zoom)))
            # Keep drawing bounded even when a pasted answer needs shortening.
            value = self.values[index][: MAX_FIELD_TEXT + 1]
            if field.kind == "check":
                if value == "1":
                    mark = box.adjusted(2 * zoom, 2 * zoom, -2 * zoom, -2 * zoom)
                    painter.drawLine(mark.topLeft(), mark.bottomRight())
                    painter.drawLine(mark.bottomLeft(), mark.topRight())
            elif field.kind != "radio" and value:
                try:
                    size = value_size(replace(field, value=value))
                except ValueError:
                    size = 6
                font = painter.font()
                font.setBold(True)
                font.setPixelSize(max(1, round(size * zoom)))
                painter.setFont(font)
                if field.kind == "multiline":
                    for i, line in enumerate(value.split("\n")[:MAX_FIELD_TEXT]):
                        baseline = box.top() + (1 + size * (1 + 1.25 * i)) * zoom
                        painter.drawText(QPointF(box.left() + 2.5 * zoom, baseline), line)
                else:
                    painter.drawText(
                        box.adjusted(2.5 * zoom, 0, 0, 0),
                        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                        value,
                    )
            painter.restore()


class _FieldPicker(ViewerTool):
    """Identify a widget in displayed points and activate on a completed click."""

    activated = Signal(int)

    def __init__(self, overlay: _FieldOverlay) -> None:
        super().__init__()
        self._overlay = overlay
        self._pressed = -1

    def _at(self, page: int | None, point: QPointF) -> int:
        for index, field in enumerate(self._overlay.fields):
            if page == field.area[0] and QRectF(*field.area[1:]).contains(point):
                return index
        return -1

    def press(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        self._pressed = self._at(page, point)
        return self._pressed >= 0

    def release(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        pressed = self._pressed
        self._pressed = -1
        if (
            pressed >= 0
            and event.button() == Qt.MouseButton.LeftButton
            and pressed == self._at(page, point)
        ):
            self.activated.emit(pressed)
        return pressed >= 0

    def cursor(self, page: int | None, point: QPointF) -> Qt.CursorShape | None:
        if self._at(page, point) >= 0:
            return Qt.CursorShape.PointingHandCursor
        return None

    def deactivated(self) -> None:
        self._pressed = -1


class FormsPdfPage(ViewerToolPage):
    SPEC_KEY = "pdf_forms"
    OPERATION = OperationType.FILL_FORM
    READY_STATUS_KEY = "forms.ready"
    FRESH_BLOCKER_KEY = "forms.stale"
    ALLOW_UNSIGNED_COPY = False

    def _build_settings(self, layout: QVBoxLayout) -> None:
        self._report: FormReport | None = None
        self._inspecting: tuple[int, ...] | None = None
        inspector = self._inspector = QtDocumentInspectionRunner(self, forms=True)
        inspector.finished.connect(self._inspected)
        self.destroyed.connect(lambda: inspector.shutdown())
        self._overlay = _FieldOverlay()
        self._view.add_overlay(self._overlay)
        self._picker = _FieldPicker(self._overlay)
        self._picker.activated.connect(self._activate)
        # Reuse the rectangle gesture. Finished rectangles are immediately
        # consumed as field coordinates and never submitted as redactions.
        self._draw = RedactionTool()
        self._draw.areas_changed.connect(self._drawn)
        self._drawing_overlay = RedactionOverlay(
            self._draw, QColor(_current_tokens().color_focus_primary)
        )
        self._view.add_overlay(self._drawing_overlay)
        self._mode = QComboBox()
        self._kinds = ("fill", "text", "check", "choice", "radio", "multiline", "calculated")
        self._mode.addItems([""] * len(self._kinds))
        self._field_name = QLineEdit()
        self._field_name.setMaxLength(MAX_FIELD_TEXT)
        self._options = QPlainTextEdit()
        self._lines = QPlainTextEdit()
        self._lines.textChanged.connect(self._edit)
        for box in (self._options, self._lines):
            box.setMaximumHeight(box.fontMetrics().lineSpacing() * 5)
            box.setTabChangesFocus(True)
        self._lines.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._mode.currentIndexChanged.connect(self._mode_changed)
        self._properties: dict[str, tuple[bool, bool, int, tuple[str, ...]]] = {}
        self._answers: dict[str, str] = {}
        self._when = QComboBox()
        self._when_value = QComboBox()
        self._when.currentIndexChanged.connect(self._change_source)
        self._when_value.currentIndexChanged.connect(self._set_properties)
        self._calculable = True
        self._required = QCheckBox()
        self._lock = QCheckBox()
        self._limit = QSpinBox()
        self._limit.setRange(1, MAX_FIELD_TEXT)
        self._required.toggled.connect(self._set_properties)
        self._lock.toggled.connect(self._set_properties)
        self._limit.valueChanged.connect(self._set_properties)
        self._left_operand = QComboBox()
        self._operator = QComboBox()
        self._right_operand = QComboBox()
        for code in FORM_OPERATIONS:
            self._operator.addItem("", code)
        self._summands = QListWidget()
        self._summands.setMinimumHeight(self._summands.fontMetrics().lineSpacing() * 11)
        self._summands.setMaximumHeight(self._summands.fontMetrics().lineSpacing() * 12)
        self._summands.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self._summands.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._summands.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._summands.itemChanged.connect(self._preview_rule)
        for combo in (self._operator, self._left_operand, self._right_operand):
            combo.currentIndexChanged.connect(self._preview_rule)
        self._calc_help = QLabel()
        self._calc_help.setTextFormat(Qt.TextFormat.PlainText)
        self._calc_help.setWordWrap(True)
        self._review = SecondaryButton()
        self._review.hide()
        self._review.clicked.connect(self._jump_to_answer)
        for chord, previous in (("F8", False), ("Shift+F8", True)):
            shortcut = QShortcut(QKeySequence(chord), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda back=previous: self._jump_to_answer(back))
        self._selector = QComboBox()
        self._selector.currentIndexChanged.connect(self._select)
        self._previous = IconButton()
        self._next = IconButton()
        self._previous.clicked.connect(
            lambda: self._selector.setCurrentIndex(self._selector.currentIndex() - 1)
        )
        self._next.clicked.connect(
            lambda: self._selector.setCurrentIndex(self._selector.currentIndex() + 1)
        )
        self._text = QLineEdit()
        self._text.textChanged.connect(self._edit)
        self._text.setMaxLength(256)
        self._checked = QCheckBox()
        self._checked.toggled.connect(self._edit)
        self._radio = QRadioButton()
        self._radio.setAutoExclusive(False)
        self._radio.clicked.connect(self._choose_radio)
        self._choice = QComboBox()
        self._choice.currentIndexChanged.connect(self._edit)
        self._editors: dict[str, QWidget] = {
            "text": self._text,
            "multiline": self._lines,
            "check": self._checked,
            "radio": self._radio,
            "choice": self._choice,
        }
        for combo in (
            self._selector,
            self._choice,
            self._left_operand,
            self._right_operand,
            self._when,
            self._when_value,
        ):
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
        self._undo = SecondaryButton()
        self._undo.clicked.connect(self._remove_last)
        self._flatten = QCheckBox()
        self._flatten.toggled.connect(self._settings_changed)
        self._help = QLabel()
        self._help.setObjectName("HelpText")
        self._help.setWordWrap(True)
        layout.addWidget(self._mode)
        layout.addWidget(self._field_name)
        layout.addWidget(self._options)
        layout.addWidget(self._operator)
        layout.addWidget(self._left_operand)
        layout.addWidget(self._right_operand)
        layout.addWidget(self._calc_help)
        layout.addWidget(self._summands)
        layout.addWidget(self._review)
        navigation = QHBoxLayout()
        navigation.setSpacing(SPACING["xs"])
        navigation.addWidget(self._previous)
        navigation.addWidget(self._selector, 1)
        navigation.addWidget(self._next)
        layout.addLayout(navigation)
        for widget in (
            *self._editors.values(),
            self._required,
            self._when,
            self._when_value,
            self._lock,
            self._limit,
            self._undo,
            self._flatten,
            self._help,
        ):
            layout.addWidget(widget)

    def _set_settings_texts(self, locale: Locale) -> None:
        for box, key in (
            (self._field_name, "name"),
            (self._options, "options"),
            (self._lines, "lines"),
        ):
            box.setPlaceholderText(tr("forms." + key, locale))
            box.setAccessibleName(box.placeholderText())
        for index, kind in enumerate(self._kinds):
            key = "fill" if index == 0 else "add_" + kind
            self._mode.setItemText(index, tr("forms." + key, locale))
        for widget, key in (
            (self._mode, "mode"),
            (self._selector, "field"),
            (self._text, "value"),
            (self._choice, "value"),
            (self._left_operand, "left_operand"),
            (self._right_operand, "right_operand"),
            (self._operator, "operator"),
            (self._summands, "summands"),
            (self._limit, "length"),
            (self._when, "condition"),
            (self._when_value, "condition_value"),
        ):
            widget.setAccessibleName(tr("forms." + key, locale))
        for index, code in enumerate(FORM_OPERATIONS):
            self._operator.setItemText(index, tr("forms.operation." + code, locale))
        self._limit.setPrefix(tr("forms.length", locale) + " ")
        self._required.setText(tr("forms.required", locale))
        self._lock.setText(tr("forms.lock", locale))
        self._text.setPlaceholderText(tr("forms.value", locale))
        self._checked.setText(tr("forms.checked", locale))
        self._radio.setText(tr("forms.radio", locale))
        for widget, key, caption in (
            (self._previous, "previous", "left"),
            (self._next, "next", "right"),
        ):
            widget.setText(tr("forms." + caption, locale))
            widget.setToolTip(tr("forms." + key, locale))
            widget.setAccessibleName(widget.toolTip())
        self._review.setToolTip(tr("forms.review_help", locale))
        self._review.setAccessibleDescription(self._review.toolTip())
        self._flatten.setText(tr("forms.flatten", locale))
        self._help.setText(tr("forms.help", locale))
        self._undo.setText(tr("forms.undo", locale))
        self._load_condition()
        self._display_mode()

    def _reset_settings(self) -> None:
        self._inspecting = None
        self._inspector.cancel()
        self._report = None
        self._review.hide()
        self._overlay.selected = -1
        self._properties.clear()
        self._calculable = True
        self._left_operand.clear()
        self._right_operand.clear()
        self._summands.clear()
        self._overlay.fields.clear()
        self._overlay.values.clear()
        self._draw.clear()
        self._options.clear()
        self._field_name.clear()
        self._flatten.setChecked(False)
        self._mode.setCurrentIndex(0)
        self._list_fields()

    def _document_loaded(self, error) -> None:  # noqa: ANN001
        super()._document_loaded(error)
        self._inspect()

    def _inspect(self) -> None:
        if (
            self._page_count
            and self._input_path
            and not self._inspector.is_running()
            and self._report is None
        ):
            self._inspecting = self._loaded_identity
            self._inspector.start(self._input_path)

    def _inspected(self, report: FormReport) -> None:
        if self._inspecting != self._loaded_identity:
            self._inspect()
            return
        self._report = report
        self._overlay.fields = list(report.fields)
        self._overlay.values = [field.value for field in report.fields]
        self._list_fields()
        if not report.fields and not report.error:
            self._mode.setCurrentIndex(1)
        self._settings_changed()

    def _list_fields(self, selected: int = 0) -> None:
        with QSignalBlocker(self._selector):
            self._selector.clear()
            for field in self._overlay.fields:
                label = field.name
                if field.calculation:
                    op, *sources = field.calculation
                    symbol = {
                        "add": "+",
                        "sum": "+",
                        "subtract": "\N{MINUS SIGN}",
                        "multiply": "\N{MULTIPLICATION SIGN}",
                        "divide": "÷",
                        "percent": "\N{MULTIPLICATION SIGN}",
                    }[op]
                    label += " = " + f" {symbol} ".join(sources)
                    if op == "percent":
                        label += " %"
                if field.kind == "radio":
                    label += f" · {field.choices[0]}"
                row = f"{field.area[0] + 1} · {label}"
                self._selector.addItem(row, row)
            self._selector.setCurrentIndex(selected if self._overlay.fields else -1)
        self._recalculate()
        self._select(self._selector.currentIndex())

    def _select(self, index: int) -> None:
        self._overlay.selected = index
        field = self._overlay.fields[index] if index >= 0 else None
        value = self._overlay.values[index] if field else ""
        with (
            QSignalBlocker(self._text),
            QSignalBlocker(self._lines),
            QSignalBlocker(self._checked),
            QSignalBlocker(self._choice),
        ):
            self._text.setText(value if field and field.kind == "text" else "")
            self._lines.setPlainText(value if field and field.kind == "multiline" else "")
            self._checked.setChecked(value == "1")
            self._radio.setChecked(value == "1")
            self._choice.clear()
            if field and field.kind == "choice":
                self._choice.addItems(["", *field.choices])
                self._choice.setCurrentText(value)
        if field:
            required, locked, limit, rule = self._field_settings(field)
            with (
                QSignalBlocker(self._required),
                QSignalBlocker(self._lock),
                QSignalBlocker(self._limit),
            ):
                self._required.setChecked(required or bool(rule))
                self._required.setEnabled(not (field.required or field.required_when))
                self._lock.setChecked(locked)
                self._limit.setMaximum(field.limit)
                self._limit.setValue(limit)
        self._load_condition()
        self._reveal_field()
        self._display_mode()
        self._overlay.changed.emit()

    def _reveal_field(self) -> None:
        index = self._overlay.selected
        if index < 0 or not self._page_count:
            return
        field = self._overlay.fields[index]
        page = field.area[0]
        if page >= self._page_count or self._view.page_rect(page).isEmpty():
            return
        center = QRectF(*field.area[1:]).center()
        point = self._view.to_view(page, center)
        viewport = self._view.viewport()
        visible = viewport.visibleRegion().boundingRect()
        if visible.isEmpty():
            visible = viewport.rect()
        if not visible.top() <= point.y() <= visible.bottom():
            bar = self._view.verticalScrollBar()
            bar.setValue(round(bar.value() + point.y() - visible.center().y()))
        if not visible.left() <= point.x() <= visible.right():
            bar = self._view.horizontalScrollBar()
            bar.setValue(round(bar.value() + point.x() - visible.center().x()))
        # On short windows the outer panel can hide the bottom of the last page.
        point = self._view.to_view(page, center).toPoint()
        if not visible.contains(point):
            scroll = self.findChild(QScrollArea, options=Qt.FindChildOption.FindDirectChildrenOnly)
            if scroll:
                position = viewport.mapTo(scroll.widget(), point)
                scroll.ensureVisible(position.x(), position.y())

    def _activate(self, index: int) -> None:
        self._selector.setCurrentIndex(index)
        field = self._overlay.fields[index]
        if field.locked:
            return
        if field.kind == "check":
            self._checked.toggle()
        elif field.kind == "radio":
            self._choose_radio()
        elif field.kind == "choice":
            self._choice.setFocus()
            self._choice.showPopup()
        elif field.kind == "multiline":
            self._lines.setFocus()
        else:
            self._text.setFocus()
            self._text.selectAll()

    def _choose_radio(self) -> None:
        index = self._overlay.selected
        current = self._overlay.fields[index]
        if current.kind != "radio" or current.locked:
            return
        for i, item in enumerate(self._overlay.fields):
            if item.name == current.name:
                self._overlay.values[i] = "1" if i == index else "0"
        self._radio.setChecked(True)
        self._recalculate()
        self._overlay.changed.emit()
        self._settings_changed()

    def _mode_changed(self) -> None:
        if self._kinds[self._mode.currentIndex()] == "calculated":
            names = list(self._operands())
            with (
                QSignalBlocker(self._left_operand),
                QSignalBlocker(self._right_operand),
                QSignalBlocker(self._summands),
            ):
                for combo in (self._left_operand, self._right_operand):
                    combo.clear()
                    combo.addItems(names)
                if len(names) > 1:
                    self._right_operand.setCurrentIndex(1)
                self._summands.clear()
                for name in names:
                    item = QListWidgetItem(name, self._summands)
                    item.setCheckState(Qt.CheckState.Unchecked)
        self._display_mode()
        self._settings_changed()

    def _current_rule(self) -> tuple[str, ...]:
        op = str(self._operator.currentData())
        if op == "sum":
            sources = (self._summands.item(i) for i in range(self._summands.count()))
            return (
                op,
                *(item.text() for item in sources if item.checkState() == Qt.CheckState.Checked),
            )
        return op, self._left_operand.currentText(), self._right_operand.currentText()

    def _preview_rule(self) -> None:
        calculation = self._kinds[self._mode.currentIndex()] == "calculated"
        multiple = self._operator.currentData() == "sum"
        self._operator.setVisible(calculation)
        self._summands.setVisible(calculation and multiple)
        self._calc_help.setVisible(calculation)
        for combo in (self._left_operand, self._right_operand):
            combo.setVisible(calculation and not multiple)
        if not calculation:
            self._calc_help.clear()
            return
        key = "calc_help"
        if multiple:
            key = "summands"
        elif self._operator.currentData() == "percent":
            key = "percent_help"
        hint = tr("forms." + key, self._locale)
        rule = self._current_rule()
        if not self._left_operand.count():
            hint = tr("forms.calc_sources", self._locale)
        elif not multiple or 3 <= len(rule) <= MAX_OPTIONS + 1:
            try:
                amount = calculated_value(rule, self._operands())
            except ValueError:
                hint = tr("forms.calc_invalid", self._locale)
            else:
                localized = (
                    amount.replace(",", ".") if self._locale == "en" else amount.replace(".", ",")
                )
                if multiple:
                    hint = tr("forms.sum_ready", self._locale, count=len(rule) - 1)
                hint += " " + tr("forms.preview", self._locale, value=localized or "—")
        self._calc_help.setText(hint)

    def _display_mode(self) -> None:
        drawing = self._mode.currentIndex() != 0
        index = self._overlay.selected
        field = self._overlay.fields[index] if index >= 0 else None
        self._preview_rule()
        changeable = bool(field and not drawing and not field.locked)
        self._required.setVisible(changeable)
        configure = changeable and self._required.isChecked() and self._when.count() > 1
        conditional = configure and self._when.currentIndex() > 0
        self._when.setVisible(configure and not self._lock.isChecked())
        self._when_value.setVisible(conditional)
        self._lock.setVisible(changeable and not conditional)
        self._help.setText(tr("forms.help", self._locale))
        if conditional and field:
            active = self._is_required(field)
            self._help.setText(tr("forms.active" if active else "forms.optional", self._locale))
        self._limit.setVisible(bool(changeable and field and field.kind in ("text", "multiline")))
        self._field_name.setVisible(drawing)
        self._options.setVisible(self._mode.currentIndex() in (3, 4))
        self._selector.setVisible(not drawing and field is not None)
        self._previous.setVisible(not drawing and field is not None)
        self._next.setVisible(not drawing and field is not None)
        self._previous.setEnabled(index > 0)
        self._next.setEnabled(index + 1 < len(self._overlay.fields))
        description = ""
        if field:
            page = tr("thumbnails.page_label", self._locale, page=field.area[0] + 1)
            description = f"{page} · {field.name}"
            if field.kind == "radio":
                description += " · " + field.choices[0]
            if self._is_required(field):
                description += " · " + tr("forms.required", self._locale)
        for kind, widget in self._editors.items():
            current = field is not None and field.kind == kind
            widget.setVisible(not drawing and current)
            widget.setEnabled(field is not None and not field.locked)
            widget.setAccessibleDescription(description if current else "")
        self._undo.setVisible(
            self._report is not None and len(self._overlay.fields) > len(self._report.fields)
        )
        if self._page_count:
            key = "draw" if drawing else "locked" if field and field.locked else "ready"
            self._status_label.setText(tr("forms." + key, self._locale))

    def _field_settings(self, item: FormField) -> tuple[bool, bool, int, tuple[str, ...]]:
        return self._properties.get(
            item.name, (item.required, item.locked, item.limit, item.required_when)
        )

    def _is_required(self, item: FormField) -> bool:
        required, _, _, rule = self._field_settings(item)
        return self._answers.get(rule[0]) == rule[1] if rule else required

    def _refresh_requirements(self) -> None:
        with QSignalBlocker(self._selector):
            for index, item in enumerate(self._overlay.fields):
                label = self._selector.itemData(index)
                if self._is_required(item):
                    label = "* " + label
                if self._selector.itemText(index) != label:
                    self._selector.setItemText(index, label)

    def _load_condition(self) -> None:
        index = self._overlay.selected
        with QSignalBlocker(self._when), QSignalBlocker(self._when_value):
            self._when.clear()
            self._when_value.clear()
            if index < 0:
                return
            field = self._overlay.fields[index]
            if field.locked or (field.required and not field.required_when):
                return
            rule = self._field_settings(field)[3]
            self._when.addItem(tr("forms.always", self._locale), "")
            for name in condition_choices(self._overlay.fields):
                if name != field.name:
                    self._when.addItem(tr("forms.when", self._locale, field=name), name)
            self._when.setEnabled(not field.required_when)
            self._when_value.setEnabled(not field.required_when)
            if rule:
                self._when.setCurrentIndex(self._when.findData(rule[0]))
                self._load_answers()
                self._when_value.setCurrentIndex(self._when_value.findData(rule[1]))

    def _load_answers(self) -> None:
        with QSignalBlocker(self._when_value):
            self._when_value.clear()
            name = self._when.currentData()
            if not name:
                return
            fields = self._overlay.fields
            checkbox = any(f.name == name and f.kind == "check" for f in fields)
            for value in condition_choices(fields)[name]:
                caption = tr("forms.state." + value, self._locale) if checkbox else value
                self._when_value.addItem(caption, value)

    def _change_source(self) -> None:
        self._load_answers()
        self._set_properties()

    def _operands(self) -> dict[str, str]:
        return {
            field.name: value
            for field, value in zip(self._overlay.fields, self._overlay.values, strict=True)
            if field.kind == "text"
        }

    def _recalculate(self) -> None:
        self._calculable = True
        self._answers = form_selections(
            zip(self._overlay.fields, self._overlay.values, strict=True)
        )
        self._refresh_requirements()
        values = form_values(zip(self._overlay.fields, self._overlay.values, strict=True))
        for i, field in enumerate(self._overlay.fields):
            if field.calculation:
                self._overlay.values[i] = values.get(field.name, "")
                if field.name not in values:
                    self._calculable = False

    def _set_properties(self) -> None:
        index = self._overlay.selected
        if index < 0:
            return
        field = self._overlay.fields[index]
        if not field.locked:
            if not self._required.isChecked() and self._when.currentIndex() > 0:
                with QSignalBlocker(self._when):
                    self._when.setCurrentIndex(0)
                self._load_answers()
            condition = ()
            if self._when.currentIndex() > 0:
                condition = (self._when.currentData(), self._when_value.currentData())
            self._properties[field.name] = (
                self._required.isChecked(),
                self._lock.isChecked(),
                self._limit.value(),
                condition,
            )
            self._refresh_requirements()
            self._display_mode()
            self._settings_changed()

    def _effective(self, item: FormField, value: str) -> FormField:
        _, locked, limit, rule = self._field_settings(item)
        return replace(
            item,
            required=self._is_required(item),
            required_when=rule,
            locked=locked,
            limit=limit,
            value=value,
        )

    def _edit(self) -> None:
        index = self._overlay.selected
        if index < 0:
            return
        field = self._overlay.fields[index]
        value = self._text.text()
        if field.kind == "check":
            value = "1" if self._checked.isChecked() else "0"
        elif field.kind == "choice":
            value = self._choice.currentText()
        elif field.kind == "multiline":
            # Preserve the draft when navigating away. FormField rejects overlong exports.
            value = self._lines.toPlainText()
        self._overlay.values[index] = value
        self._recalculate()
        self._overlay.changed.emit()
        self._settings_changed()

    def _drawn(self) -> None:
        if not self._draw.areas():
            return
        page, x, y, w, h = self._draw.areas()[-1]
        with QSignalBlocker(self._draw):
            self._draw.clear()
        if not self._calculable:
            self._status_label.setText(tr("forms.calc_invalid", self._locale))
            return
        fields = self._overlay.fields
        if len(fields) >= MAX_FIELDS:
            self._status_label.setText(tr("forms.maximum", self._locale, count=MAX_FIELDS))
            return
        names = {f.name for f in fields}
        name = next(f"Field_{i}" for i in range(1, MAX_FIELDS + 1) if f"Field_{i}" not in names)
        name = self._field_name.text().strip() or name
        kind = self._kinds[self._mode.currentIndex()]
        if name in names or "." in name:
            self._status_label.setText(tr("forms.invalid_name", self._locale))
            return
        options = ()
        if kind in ("choice", "radio"):
            options = tuple(
                line.strip() for line in self._options.toPlainText().splitlines() if line.strip()
            )
            if not 2 <= len(options) <= MAX_OPTIONS or len(set(options)) != len(options):
                self._status_label.setText(tr("forms.invalid_options", self._locale))
                return
        try:
            area = (page, round(x, 4), round(y, 4), round(w, 4), round(h, 4))
            if kind == "calculated":
                rule = self._current_rule()
                if rule[0] == "sum" and not 3 <= len(rule) <= MAX_OPTIONS + 1:
                    self._status_label.setText(tr("forms.summands", self._locale))
                    return
                try:
                    amount = calculated_value(rule, self._operands())
                except ValueError:
                    self._status_label.setText(tr("forms.calc_invalid", self._locale))
                    return
                added = (FormField(name, "text", area, amount, locked=True, calculation=rule),)
                value_size(added[0])
            else:
                added = create_fields(name, kind, area, options)
            if len(added) + len(fields) > MAX_FIELDS:
                self._status_label.setText(tr("forms.maximum", self._locale, count=MAX_FIELDS))
                return
            existing = tuple(
                self._effective(f, v) for f, v in zip(fields, self._overlay.values, strict=True)
            )
            validate_fields((*existing, *added))
            if any(
                f.area[0] == page and QRectF(*f.area[1:]).intersects(QRectF(*area[1:]))
                for f in fields
            ):
                raise ValueError
        except ValueError:
            self._status_label.setText(
                tr("forms.option_size" if options else "forms.rectangle", self._locale)
            )
            return
        first = len(fields)
        fields.extend(added)
        self._overlay.values.extend(item.value for item in added)
        self._list_fields(first)
        self._mode.setCurrentIndex(0)
        self._field_name.clear()
        self._options.clear()
        if kind == "text":
            self._text.setFocus()
        if kind == "multiline":
            self._lines.setFocus()

    def _remove_last(self) -> None:
        if not self._report or len(self._overlay.fields) <= len(self._report.fields):
            return
        name = self._overlay.fields[-1].name
        for index, field in enumerate(self._overlay.fields):
            rule = self._field_settings(field)[3]
            if rule and rule[0] == name:
                self._mode.setCurrentIndex(0)
                self._selector.setCurrentIndex(index)
                self._status_label.setText(tr("forms.in_use", self._locale))
                return
        self._properties.pop(name, None)
        while self._overlay.fields and self._overlay.fields[-1].name == name:
            self._overlay.fields.pop()
            self._overlay.values.pop()
        self._list_fields(len(self._overlay.fields) - 1)
        if not self._overlay.fields:
            self._mode.setCurrentIndex(1)
        elif self._kinds[self._mode.currentIndex()] == "calculated":
            self._mode_changed()
        self._settings_changed()

    def _checked_fields(self) -> tuple[tuple[FormField, ...], list[int]]:
        updates = []
        invalid = []
        for index, (field, value) in enumerate(
            zip(self._overlay.fields, self._overlay.values, strict=True)
        ):
            try:
                item = self._effective(field, value)
                value_size(item)
            except ValueError:
                invalid.append(index)
                item = field
            updates.append(item)
        return tuple(updates), invalid

    def _review_order(self, index: int) -> tuple[int, int]:
        return self._overlay.fields[index].area[0], index

    def _review_targets(self) -> list[int]:
        fields, invalid = self._checked_fields()
        # Interactive drafts may keep blanks. Review them before the final export.
        targets = set(invalid).union(missing_required(fields, flatten=True))
        editable = (i for i in targets if not self._overlay.fields[i].locked)
        return sorted(editable, key=self._review_order)

    def _jump_to_answer(self, previous: bool = False) -> None:
        if not self._review.isEnabled() or not (targets := self._review_targets()):
            return
        current = self._review_order(self._overlay.selected)
        offset = (
            bisect_left(targets, current, key=self._review_order) - 1
            if previous
            else bisect_right(targets, current, key=self._review_order)
        )
        index = targets[offset % len(targets)]
        self._mode.setCurrentIndex(0)
        navigator = self._view.pageNavigator()
        page = self._overlay.fields[index].area[0]
        if navigator.currentPage() != page:
            navigator.jump(page)
        self._selector.setCurrentIndex(index)
        # Focusing a checkbox or radio button must never select the answer.
        editor = self._editors[self._overlay.fields[index].kind]
        editor.setFocus(Qt.FocusReason.ShortcutFocusReason)
        QTimer.singleShot(0, self, self._reveal_field)

    def _settings_running(self, running: bool) -> None:
        ready = bool(
            self._report and not self._report.error and not self._source_check.has_signature()
        )
        self._settings_panel.setEnabled(ready and not running)
        count = len(self._review_targets()) if ready else 0
        self._review.setVisible(count > 0)
        self._review.setText(tr("forms.review", self._locale, count=count))
        tool = self._picker if self._mode.currentIndex() == 0 else self._draw
        self._view.set_active_tool(tool if ready and not running else None)

    def _settings_blocker(self) -> str:
        if self._source_check.has_signature():
            return tr("forms.signed", self._locale)
        if self._report is None:
            return tr("forms.loading", self._locale)
        if self._report.error:
            return tr("forms." + self._report.error, self._locale)
        if not self._overlay.fields:
            return tr("forms.empty", self._locale)
        if not self._calculable:
            return tr("forms.calc_invalid", self._locale)
        fields, invalid = self._checked_fields()
        if invalid:
            index = invalid[0]
            limit = self._field_settings(fields[index])[2]
            return tr("forms.invalid", self._locale, number=index + 1, limit=limit)
        missing = empty_required(fields, flatten=self._flatten.isChecked())
        if missing:
            number = next(i for i, f in enumerate(fields, 1) if f.name == missing)
            return tr("forms.missing", self._locale, number=number)
        if not self._flatten.isChecked() and fields == self._report.fields:
            return tr("forms.unchanged", self._locale)
        return ""

    def _job_options(self) -> dict[str, object]:
        fields = tuple(
            self._effective(item, value)
            for item, value in zip(self._overlay.fields, self._overlay.values, strict=True)
        )
        return {"fields": fields, "flatten": self._flatten.isChecked()}

    def _result_message(self, result: JobResult) -> str:
        message = job_result_message(result, self._locale, "forms")
        if result.success:
            key = "forms.flattened" if self._flatten.isChecked() else "forms.editable"
            message += "\n" + tr(key, self._locale, count=len(self._overlay.fields))
        return message
