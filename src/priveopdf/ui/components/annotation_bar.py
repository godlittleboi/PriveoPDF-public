"""Keyboard-accessible actions that stay above the page while editing."""

from __future__ import annotations

from functools import partial
from itertools import pairwise

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap, QResizeEvent
from PySide6.QtWidgets import QComboBox, QFrame, QMenu, QSizePolicy, QSpinBox, QToolButton, QWidget

from priveopdf.domain.edits import INKS
from priveopdf.ui.components.cards import _current_tokens
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SIZES, SPACING

LABELS = {
    "select": "edit.select",
    "text": "edit.text",
    "image": "annotate.image",
    "table": "edit.table",
    "link": "annotate.link",
    "pen": "annotate.pen",
    "highlight": "annotate.highlight",
    "other": "annotate.more",
    "delete": "annotate.delete",
    "sign": "annotate.sign",
}
MENUS = {
    "table": (
        ("table_insert", "edit.table_insert"),
        ("table_paste", "edit.table_paste"),
        ("table_fit", "edit.table_fit"),
        ("table_select_row", "edit.table_select_row"),
        ("table_select_col", "edit.table_select_col"),
        ("table_add_row", "edit.table_add_row"),
        ("table_add_col", "edit.table_add_col"),
        ("table_remove_row", "edit.table_remove_row"),
        ("table_remove_col", "edit.table_remove_col"),
        ("table_remove_table", "edit.table_remove_table"),
    ),
    "other": (
        ("note", "edit.note"),
        ("stamp", "edit.stamp"),
        ("box", "edit.box"),
        ("oval", "edit.oval"),
        ("arrow", "edit.arrow"),
        ("logo", "edit.logo"),
        ("replace_text", "edit.replace_text"),
        ("objects", "objects.title"),
        ("select", "edit.select"),
    ),
    "delete": (
        ("remove", "annotate.remove"),
        ("delete_object", "annotate.object"),
        ("existing", "annotate.existing"),
    ),
    "sign": (
        ("certificate", "annotate.certificate"),
        ("signature", "edit.signature"),
        ("image", "annotate.signature_image"),
    ),
}


_STYLES = ("bold", "italic", "underline")
_GROUPS = (
    ("undo", "redo"),
    ("zoom",),
    ("select", "text"),
    ("family", "size"),
    (*_STYLES, "ink"),
    ("image", "table", "link"),
    ("pen", "highlight", "other"),
    ("delete", "sign"),
)
_ORIGINAL_FIELDS = ("source_font", "source_size", "source_ink")
_ICON = SIZES["annotation_icon"]
_MENU_EXTRA = _ICON // 2


def _draw_symbol(p: QPainter, name: str, locale: Locale) -> None:
    """Draw original single-stroke symbols on a 24-unit grid."""
    path = QPainterPath()
    if name in ("smaller", "larger"):
        p.drawLine(7, 12, 17, 12)
        if name == "larger":
            p.drawLine(12, 7, 12, 17)
    elif name in ("undo", "redo"):
        if name == "redo":
            p.translate(24, 0)
            p.scale(-1, 1)
        path.moveTo(9, 4)
        path.lineTo(3, 10)
        path.lineTo(9, 16)
        path.moveTo(4, 10)
        path.lineTo(15, 10)
        path.cubicTo(23, 10, 23, 20, 15, 20)
        path.lineTo(11, 20)
    elif name == "select":
        path.moveTo(4, 3)
        for point in ((20, 13), (13, 14), (10, 21), (4, 3)):
            path.lineTo(*point)
    elif name == "text":
        p.drawLine(4, 5, 20, 5)
        p.drawLine(4, 5, 4, 8)
        p.drawLine(20, 5, 20, 8)
        p.drawLine(12, 5, 12, 20)
        p.drawLine(9, 20, 15, 20)
    elif name == "image":
        p.drawRoundedRect(QRectF(2.5, 3.5, 19, 17), 2, 2)
        p.drawEllipse(QPointF(8, 9), 1.5, 1.5)
        path.moveTo(4, 19)
        path.lineTo(9, 14)
        path.lineTo(11, 16)
        path.lineTo(16.5, 10.5)
        path.lineTo(21, 15)
    elif name == "table":
        p.drawRoundedRect(QRectF(2, 3, 20, 18), 2, 2)
        p.drawLine(2, 9, 22, 9)
        p.drawLine(2, 15, 22, 15)
        p.drawLine(12, 3, 12, 21)
    elif name == "link":
        p.translate(12, 12)
        p.rotate(-42)
        path.moveTo(-1, -5)
        path.lineTo(-6, -5)
        path.cubicTo(-13, -5, -13, 5, -6, 5)
        path.lineTo(-1, 5)
        path.moveTo(1, -5)
        path.lineTo(6, -5)
        path.cubicTo(13, -5, 13, 5, 6, 5)
        path.lineTo(1, 5)
        p.drawLine(-5, 0, 5, 0)
    elif name == "pen":
        path.moveTo(3, 21)
        path.lineTo(4.5, 15.5)
        path.lineTo(16.5, 3.5)
        path.quadTo(18, 2, 20, 4)
        path.quadTo(22, 6, 20.5, 7.5)
        path.lineTo(8.5, 19.5)
        path.closeSubpath()
        p.drawLine(14, 6, 18, 10)
    elif name == "highlight":
        path.moveTo(15, 2)
        for point in ((6, 11), (12, 17), (21, 8), (15, 2)):
            path.lineTo(*point)
        path.moveTo(7, 12)
        path.lineTo(4, 16)
        path.lineTo(8, 17)
        path.lineTo(10, 15)
        p.drawLine(3, 21, 20, 21)
    elif name == "other":
        for x in (5, 12, 19):
            p.fillRect(QRectF(x - 1.5, 10.5, 3, 3), p.pen().color())
    elif name == "delete":
        p.drawLine(3, 6, 21, 6)
        path.moveTo(9, 6)
        path.lineTo(9, 3)
        path.lineTo(15, 3)
        path.lineTo(15, 6)
        path.moveTo(5, 6)
        path.lineTo(6.5, 21)
        path.lineTo(17.5, 21)
        path.lineTo(19, 6)
        p.drawLine(10, 10, 10, 17)
        p.drawLine(14, 10, 14, 17)
    elif name == "sign":
        path.moveTo(2, 16)
        path.cubicTo(14, 10, 13, -3, 8, 5)
        path.cubicTo(4, 12, 5, 22, 12, 12)
        path.cubicTo(13, 24, 16, 7, 19, 13)
        path.lineTo(22, 13)
        p.drawLine(3, 21, 21, 21)
    elif name in _STYLES:
        font = QFont()
        font.setPixelSize(21)
        font.setBold(name == "bold")
        font.setItalic(name == "italic")
        path.addText(QPointF(), font, tr("edit." + name, locale)[0])
        bounds = path.boundingRect()
        path.translate(
            12 - bounds.center().x(), (10 if name == "underline" else 12) - bounds.center().y()
        )
        p.fillPath(path, p.pen().color())
        if name == "underline":
            p.drawLine(5, 21, 19, 21)
        return
    p.drawPath(path)


def _icon(name: str, locale: Locale) -> QIcon:
    tokens = _current_tokens()
    width = _ICON + (_MENU_EXTRA if name in MENUS else 0)
    icon = QIcon()
    for mode, state, colour in (
        (QIcon.Mode.Normal, QIcon.State.Off, tokens.color_text_secondary),
        (QIcon.Mode.Normal, QIcon.State.On, tokens.color_text_main),
        (QIcon.Mode.Disabled, QIcon.State.Off, tokens.color_text_muted),
    ):
        pixmap = QPixmap(width * 2, _ICON * 2)
        pixmap.setDevicePixelRatio(2.0)
        pixmap.fill(Qt.GlobalColor.transparent)
        with QPainter(pixmap) as p:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.scale(_ICON / 24, _ICON / 24)
            pen = QPen(QColor(colour), 2.25 if state == QIcon.State.On else 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            if name in MENUS:
                p.drawLine(27, 11, 30, 14)
                p.drawLine(30, 14, 33, 11)
            _draw_symbol(p, name, locale)
        icon.addPixmap(pixmap, mode, state)
    return icon


class _ModeButton(QToolButton):
    def nextCheckState(self) -> None:
        # The editor confirms the mode via sync(), including when it rejects a change.
        pass


class AnnotationBar(QWidget):
    requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("AnnotationBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._locale: Locale = "en"
        self._preset = ""
        self.buttons: dict[str, QToolButton] = {}
        self._steps: dict[str, QToolButton] = {}
        self._tools: dict[str, QWidget] = {}
        self._original = False
        self._dividers: list[QFrame] = []
        for _ in range(len(_GROUPS) - 1):
            divider = QFrame(self)
            divider.setObjectName("AnnotationDivider")
            divider.hide()
            self._dividers.append(divider)
        for key in LABELS:
            button = _ModeButton(self)
            button.setCheckable(True)
            if key in MENUS:
                button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
                button.setMenu(QMenu(button))
            else:
                button.clicked.connect(partial(self._request, key))
            self.buttons[key] = button
            self._register(key, button)
        self._reflow()

    def _register(self, name: str, widget: QWidget) -> None:
        widget.setParent(self)
        widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        widget.installEventFilter(self)
        if isinstance(widget, QToolButton):
            widget.setObjectName("AnnotationAction")
            widget.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            widget.setIconSize(QSize(_ICON + (_MENU_EXTRA if name in MENUS else 0), _ICON))
            widget.setCursor(Qt.CursorShape.PointingHandCursor)
            widget.setMinimumSize(0, 0)
        else:
            widget.setObjectName("AnnotationField")
        self._tools[name] = widget
        widget.show()

    def install_tools(
        self,
        undo: QToolButton,
        redo: QToolButton,
        zoom: QComboBox,
        family: QComboBox,
        size: QSpinBox,
        styles: dict[str, QToolButton],
        ink: QComboBox,
    ) -> None:
        for name, widget in {
            "undo": undo,
            "redo": redo,
            "zoom": zoom,
            "family": family,
            "size": size,
            **styles,
            "ink": ink,
        }.items():
            self._register(name, widget)
        size.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        size.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for key, step in (("smaller", size.stepDown), ("larger", size.stepUp)):
            control = QToolButton(size)
            control.setObjectName("AnnotationStep")
            control.setIconSize(QSize(_ICON, _ICON))
            control.setCursor(Qt.CursorShape.PointingHandCursor)
            control.setAutoRepeat(True)
            control.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            control.clicked.connect(step)
            control.show()
            self._steps[key] = control
        order = [self._tools[key] for group in _GROUPS for key in group]
        # Anchor the tab chain here before returning focus to the controls only.
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        QWidget.setTabOrder(self, undo)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for first, second in pairwise(order):
            QWidget.setTabOrder(first, second)
        self._update_icons()
        self._reflow()

    def install_correction_tools(self, font: QComboBox, size: QSpinBox, ink: QComboBox) -> None:
        previous = self._tools["text"]
        for name, widget in zip(_ORIGINAL_FIELDS, (font, size, ink), strict=True):
            self._register(name, widget)
            widget.hide()
            QWidget.setTabOrder(previous, widget)
            previous = widget
        QWidget.setTabOrder(previous, self._tools["image"])

    def _request(self, key: str, _checked: bool = False) -> None:
        self.requested.emit(key)

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        self.setAccessibleName(tr("annotate.title", locale))
        for key, button in self.buttons.items():
            label = tr(LABELS[key], locale)
            button.setText(label)
            button.setAccessibleName(label)
            button.setToolTip(label)
            if key in MENUS:
                menu = button.menu()
                menu.clear()
                for command, title in MENUS[key]:
                    action = menu.addAction(tr(title, locale))
                    action.setData(command)
                    action.triggered.connect(partial(self._request, command))
        self._update_icons()

    def _update_icons(self) -> None:
        tokens = _current_tokens()
        self._preset = tokens.preset
        for name, widget in self._tools.items():
            if isinstance(widget, QToolButton):
                widget.setIcon(_icon(name, self._locale))
        for name, key in (("family", "edit.font"), ("ink", "edit.ink"), ("size", "edit.size")):
            if name in self._tools:
                self._tools[name].setToolTip(tr(key, self._locale))
        for name, control in self._steps.items():
            label = tr("edit." + name, self._locale)
            control.setAccessibleName(label)
            control.setToolTip(label)
            control.setIcon(_icon(name, self._locale))
        ink = self._tools.get("ink")
        if isinstance(ink, QComboBox):
            for i in range(ink.count()):
                rgb = INKS.get(ink.itemData(i))
                if rgb is None:
                    continue
                swatch = QPixmap(32, 32)
                swatch.setDevicePixelRatio(2.0)
                swatch.fill(Qt.GlobalColor.transparent)
                with QPainter(swatch) as p:
                    p.setRenderHint(QPainter.RenderHint.Antialiasing)
                    p.setPen(QColor(tokens.color_text_muted))
                    p.setBrush(QColor(*rgb))
                    p.drawEllipse(QRectF(1.5, 1.5, 13, 13))
                ink.setItemIcon(i, QIcon(swatch))

    def sync(self, mode: str, selected: bool, can_import: bool) -> None:
        original = mode == "replace_text" and "source_font" in self._tools
        if original != self._original:
            self._original = original
            for name in (*_GROUPS[3], "ink"):
                self._tools[name].setVisible(not original)
            for name in _ORIGINAL_FIELDS:
                self._tools[name].setVisible(original)
            self._reflow()
        active = (
            mode
            if mode in self.buttons
            else next(
                (key for key, rows in MENUS.items() if any(command == mode for command, _ in rows)),
                "",
            )
        )
        for name, button in self.buttons.items():
            button.setChecked(name == active)
        for action in self.buttons["delete"].menu().actions():
            if action.data() == "remove":
                action.setEnabled(selected)
            elif action.data() == "existing":
                action.setEnabled(can_import)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.StyleChange and self._preset != _current_tokens().preset:
            self._update_icons()

    def eventFilter(self, watched, event) -> bool:
        if (
            isinstance(watched, QToolButton)
            and event.type() == QEvent.Type.KeyPress
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and not event.modifiers()
        ):
            if watched.menu():
                watched.showMenu()
            else:
                watched.click()
            return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._reflow()

    def minimumSizeHint(self) -> QSize:
        return QSize(240, self.height())

    def sizeHint(self) -> QSize:
        return QSize(920, self.height())

    def _reflow(self) -> None:
        """Wrap at group boundaries and keep every slot when a control is hidden."""
        pad = SPACING["xs"]
        groups = [[key for key in group if key in self._tools] for group in _GROUPS]
        if self._original:
            groups[3], groups[4] = list(_ORIGINAL_FIELDS[:2]), [*_STYLES, _ORIGINAL_FIELDS[2]]
        for small in (False, True):
            button = SIZES["annotation_compact" if small else "annotation_button"]
            gutter = 1 if small else SPACING["xs"]
            gap = gutter if small else SPACING["sm"]
            widths = {
                key: SIZES["annotation_" + key] + (0 if small else SPACING["sm"])
                if key in ("zoom", "family", "size", "ink")
                else button + (_MENU_EXTRA if key in MENUS else 0)
                for key in self._tools
            }
            if self._original:
                widths["source_font"] = widths["family"] + button
                widths["source_size"] = widths["size"] + button
                widths["source_ink"] = widths["ink"] + button
            spans = [
                sum(widths[key] for key in group) + max(0, len(group) - 1) * gutter
                for group in groups
            ]
            spacing = 2 * gap + 1
            one_row = 4 * pad + sum(spans) + (sum(map(bool, groups)) - 1) * spacing
            if one_row <= self.width():
                break
        two_rows = 4 * pad + max(sum(spans[:4]), sum(spans[4:])) + 3 * spacing
        split = "zoom" in self._tools and one_row > self.width() and two_rows <= self.width()
        x, y = 2 * pad, pad
        for index, group in enumerate(groups):
            if not group:
                continue
            if x > 2 * pad and (
                (split and index == 4) or x + spacing + spans[index] + 2 * pad > self.width()
            ):
                x, y = 2 * pad, y + button + pad
            if index:
                divider = self._dividers[index - 1]
                divider.setVisible(x > 2 * pad)
                if x > 2 * pad:
                    divider.setGeometry(x + gap, y + pad, 1, button - 2 * pad)
                    x += spacing
            for key in group:
                self._tools[key].setGeometry(x, y, widths[key], button)
                x += widths[key] + gutter
            x -= gutter
        for name, control in self._steps.items():
            offset = 1 if name == "smaller" else widths["size"] - _ICON - 1
            control.setGeometry(offset, 1, _ICON, button - 2)
            control.raise_()
        self.setFixedHeight(y + button + pad)
