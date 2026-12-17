"""Keyboard-accessible navigation for the current document, with no retained content."""

from __future__ import annotations

from bisect import bisect_left, bisect_right

from PySide6.QtCore import QEvent, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.ui.components import GhostButton, IconButton, SecondaryButton
from priveopdf.ui.components.feedback import announce
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import UPDATE_DIALOG_LAYOUT
from priveopdf.workers.render_client import MAX_SEARCH_MATCHES, RemotePdfDocument


class ReaderDetails(QDialog):
    chosen = Signal(object)

    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        document: RemotePdfDocument,
        action: str,
        **params: int,
    ):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(tr("reader." + action, locale))
        self._locale: Locale = locale
        self._document = document
        close = GhostButton(tr("options.close", locale))
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(close)
        layout = QVBoxLayout(self)
        tokens = UPDATE_DIALOG_LAYOUT
        self.setMinimumWidth(tokens.minimum_width)
        layout.setContentsMargins(*(tokens.margin_horizontal, tokens.margin_vertical) * 2)
        layout.setSpacing(tokens.spacing)
        document.pageCountChanged.connect(self.reject)
        if action == "page_text":
            text = _TextPages(document, locale, params["page"])
            text.page_changed.connect(self.chosen.emit)
            self.finished.connect(text.cancel)
            layout.addWidget(text)
            layout.addLayout(buttons)
            text.ensurePolished()
            self.setMinimumWidth(
                max(tokens.minimum_width, text.minimumSizeHint().width())
                + 2 * tokens.margin_horizontal
            )
            return
        self._status = QLabel(tr("viewer.loading", locale))
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._list = QListWidget()
        self._list.setWordWrap(True)
        self._list.setAccessibleName(self.windowTitle())
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.itemActivated.connect(self._choose)
        self._go = SecondaryButton(tr("reader.activate", locale))
        self._go.clicked.connect(self._choose)
        self._go.setEnabled(False)
        buttons.insertWidget(1, self._go)
        layout.addWidget(self._status)
        layout.addWidget(self._list)
        layout.addLayout(buttons)
        self._request: int | None = None
        if action == "matches":
            return
        self._request = document.request(action, **params)
        document.resultReady.connect(self._result)
        self.finished.connect(self._cancel)

    def show_matches(self, matches, row: int) -> None:
        for index, (target, label) in enumerate(matches):
            page = tr("thumbnails.page_label", self._locale, page=target + 1)
            self._add(f"{page} · {label}", index)
        self._ready(row)
        self.open()

    def _cancel(self) -> None:
        if self._request is not None:
            self._document.cancel_request(self._request)
            self._request = None

    def _choose(self) -> None:
        item = self._list.currentItem()
        if item is not None:
            target = item.data(Qt.ItemDataRole.UserRole)
            self.accept()
            self.chosen.emit(target)

    def _result(self, request, action, result):
        if request != self._request:
            return
        self._request = None
        if not isinstance(result, dict) or "error" in result:
            self._status.setText(tr("reader.read_error", self._locale))
            return
        for _rect, destination in result.get("links", ()):
            if isinstance(destination, str):
                self._add(destination, destination)
            elif 0 <= destination < self._document.pageCount():
                self._add(
                    tr("thumbnails.page_label", self._locale, page=destination + 1), destination
                )
        for target, depth, label in result.get("entries", ()):
            if target < self._document.pageCount():
                page = tr("thumbnails.page_label", self._locale, page=target + 1)
                self._add("  " * depth + page + " · " + label, target)
        self._ready()

    def _add(self, text: str, target: object) -> None:
        item = QListWidgetItem(text)
        item.setData(Qt.ItemDataRole.UserRole, target)
        self._list.addItem(item)

    def _ready(self, row: int = 0) -> None:
        if self._list.count():
            self._status.hide()
            self._go.setEnabled(True)
            self._list.setCurrentRow(row)
            self._list.setFocus()
        else:
            self._status.setText(tr("reader.empty", self._locale))


class _TextPages(QWidget):
    """Keep a single accessible text buffer while moving through a document."""

    page_changed = Signal(int)

    def __init__(self, document: RemotePdfDocument, locale: Locale, page: int):
        super().__init__()
        self._document = document
        self._locale: Locale = locale
        self._page_id: int | None = None
        self._search_id: int | None = None
        self._matches: list[int] = []
        self._match = -1
        self._body: QPlainTextEdit | None = None
        self._page = page
        self._number = QSpinBox()
        self._number.setRange(1, document.pageCount())
        self._number.setKeyboardTracking(False)
        self._number.setPrefix(tr("viewer.page_number.prefix", locale))
        self._number.setSuffix(f" / {document.pageCount()}")
        self._number.setAccessibleName(tr("viewer.page_number.accessible", locale))
        self._number.setToolTip(
            tr("viewer.page_number.tooltip", locale, total=document.pageCount()) + " (Ctrl+G)"
        )
        self._number.setValue(page + 1)
        self._number.valueChanged.connect(lambda n: self._load(n - 1))
        self._number.installEventFilter(self)
        self._previous = SecondaryButton(tr("viewer.previous", locale))
        self._next = SecondaryButton(tr("viewer.next", locale))
        for button, step, shortcut in (
            (self._previous, -1, "Ctrl+PgUp"),
            (self._next, 1, "Ctrl+PgDown"),
        ):
            button.setAutoDefault(False)
            button.setToolTip(f"{button.text()} ({shortcut})")
            button.setAccessibleDescription(shortcut)
            button.setMinimumWidth(
                button.fontMetrics().horizontalAdvance(button.text())
                + 2 * UPDATE_DIALOG_LAYOUT.margin_horizontal
            )
            button.clicked.connect(lambda _, step=step: self._load(self._page + step))
            QShortcut(QKeySequence(shortcut), self, lambda step=step: self._load(self._page + step))
        self._query = QLineEdit()
        self._query.setMaxLength(256)
        self._query.setClearButtonEnabled(True)
        self._query.setAccessibleName(tr("viewer.search.placeholder", locale))
        self._query.setPlaceholderText(tr("viewer.search.open", locale))
        self._query.textChanged.connect(self._clear_search)
        self._query.installEventFilter(self)
        self._count = QLabel()
        self._back = IconButton("↑")
        self._forward = IconButton("↓")
        for button, step, key in (
            (self._back, -1, "viewer.search.previous"),
            (self._forward, 1, "viewer.search.next"),
        ):
            button.setAutoDefault(False)
            button.setToolTip(tr(key, locale))
            button.setAccessibleName(button.toolTip())
            button.clicked.connect(lambda _, step=step: self._find(step))
        self._clear_search()
        for key, widget in (("Ctrl+F", self._query), ("Ctrl+G", self._number)):
            QShortcut(QKeySequence(key), self, lambda w=widget: self._focus(w))
        QShortcut(QKeySequence("F3"), self, lambda: self._find(1))
        QShortcut(QKeySequence("Shift+F3"), self, lambda: self._find(-1))
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(UPDATE_DIALOG_LAYOUT.spacing)
        for controls in (
            (self._previous, self._number, self._next),
            (self._query, self._count, self._back, self._forward),
        ):
            row = QHBoxLayout()
            for control in controls:
                row.addWidget(control)
            self._layout.addLayout(row)
        self._layout.addWidget(self._status)
        self._status.setMinimumHeight(UPDATE_DIALOG_LAYOUT.details_minimum_height)
        document.resultReady.connect(self._result)
        self._load(page)

    def _focus(self, widget):
        widget.setFocus()
        widget.selectAll()

    def eventFilter(self, watched, event):
        if (
            isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        ):
            if watched is self._body and not self._matches:
                return False
            if watched is self._query or watched is self._body:
                self._find(-1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1)
            else:
                self._number.interpretText()
                if self._body is not None and self._body.isVisible():
                    self._body.setFocus()
            return True
        return False

    def _clear_search(self):
        if self._search_id is not None:
            self._document.cancel_request(self._search_id)
            self._search_id = None
        if self._matches and self._body is not None:
            cursor = self._body.textCursor()
            cursor.clearSelection()
            self._body.setTextCursor(cursor)
        self._matches.clear()
        self._match = -1
        self._count.clear()
        for button in self._back, self._forward:
            button.setEnabled(bool(self._query.text().strip()))

    def cancel(self):
        self._clear_search()
        if self._page_id is not None:
            self._document.cancel_request(self._page_id)
            self._page_id = None

    def _load(self, page: int, *, selected=False):
        if not 0 <= page < self._document.pageCount():
            return
        if not selected:
            self._clear_search()
        if self._page_id is not None:
            self._document.cancel_request(self._page_id)
        if self._body is not None:
            self._body.clear()
            self._body.hide()
        self._status.setText(tr("viewer.loading", self._locale))
        self._status.show()
        self._previous.setEnabled(page > 0)
        self._next.setEnabled(page + 1 < self._document.pageCount())
        with QSignalBlocker(self._number):
            self._number.setValue(page + 1)
        if self._page != page:
            self._page = page
            self.page_changed.emit(page + 1)
        self._page_id = self._document.request("page_text", page=page)

    def _find(self, step: int):
        query = " ".join(self._query.text().split())
        if not query:
            self._focus(self._query)
        elif self._matches:
            self._select((self._match + step) % len(self._matches))
        elif self._search_id is None:
            self._backwards = step < 0
            self._search_id = self._document.request("search", query=query)
            self._count.setText(tr("viewer.search.running", self._locale))

    def _select(self, index):
        self._match = index
        page = self._matches[index]
        if self._page != page:
            self._load(page, selected=True)
        elif self._page_id is None:
            self._show_match()

    def _show_match(self):
        key = (
            "viewer.search.count_more"
            if len(self._matches) == MAX_SEARCH_MATCHES
            else "viewer.search.count"
        )
        count = tr(key, self._locale, current=self._match + 1, total=len(self._matches))
        self._count.setText(count)
        body = self._body
        if body is not None and body.isVisible():
            occurrence = self._match - bisect_left(self._matches, self._page)
            query = " ".join(self._query.text().split())
            cursor = body.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            for _ in range(occurrence + 1):
                cursor = body.document().find(query, cursor)
                if cursor.isNull():
                    break
            if not cursor.isNull():
                body.setTextCursor(cursor)
                body.ensureCursorVisible()
            body.setFocus()
        announce(self, tr("reader.text_result", self._locale, count=count, page=self._page + 1))

    def _result(self, request, action, result):
        failed = not isinstance(result, dict) or "error" in result
        if action == "search" and request == self._search_id:
            self._search_id = None
            if not failed:
                self._matches = sorted(
                    page for page, _ in result["matches"] if page < self._document.pageCount()
                )
            if self._matches:
                first = (
                    bisect_right(self._matches, self._page) - 1
                    if self._backwards
                    else bisect_left(self._matches, self._page)
                )
                self._select(first % len(self._matches))
            else:
                message = tr(
                    "viewer.search.failed" if failed else "viewer.search.none", self._locale
                )
                self._count.setText(message)
                announce(self, message)
        elif action == "page_text" and request == self._page_id:
            self._page_id = None
            name = tr(
                "viewer.page_status",
                self._locale,
                page=self._page + 1,
                total=self._document.pageCount(),
            )
            if failed or not result["text"].strip():
                warning = tr("reader.read_error" if failed else "reader.no_text", self._locale)
                self._status.setText(warning)
                announce(self, f"{name}. {warning}")
            else:
                self._status.hide()
                if self._body is None:
                    self._body = QPlainTextEdit()
                    self._body.setReadOnly(True)
                    self._body.setTextInteractionFlags(
                        Qt.TextInteractionFlag.TextSelectableByKeyboard
                        | Qt.TextInteractionFlag.TextSelectableByMouse
                    )
                    self._body.setTabChangesFocus(True)
                    self._body.installEventFilter(self)
                    self._body.setAccessibleName(tr("reader.page_text", self._locale))
                    self._body.setMinimumHeight(UPDATE_DIALOG_LAYOUT.details_minimum_height)
                    self._layout.addWidget(self._body)
                self._body.setAccessibleDescription(name)
                self._body.setPlainText(result["text"])
                self._body.show()
                if not self._query.hasFocus():
                    self._body.setFocus()
                announce(self, name)
            if self._matches:
                self._show_match()
