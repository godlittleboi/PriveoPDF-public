"""Edit text or add page marks in a new copy on the shared reader."""

from __future__ import annotations

import tempfile
import time
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QRectF, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import (
    QFocusEvent,
    QFontDatabase,
    QHideEvent,
    QKeySequence,
    QShortcut,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenuBar,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.editor_recovery import (
    EditorInput,
    InputTask,
    claim_folder,
    discard_input,
    folder_name,
    input_folder,
    release_folder,
)
from priveopdf.domain.edits import (
    FAMILIES,
    FREEHAND,
    IMAGE_KINDS,
    INKS,
    KINDS,
    MAX_REPLACEMENT,
    TEXT_FONTS,
    TEXT_KINDS,
    Artwork,
    Mark,
    TextChange,
    TextSpan,
    check_marks,
    face_parts,
    text_face,
)
from priveopdf.domain.jobs import (
    JobRequest,
    JobResult,
    OperationType,
)
from priveopdf.domain.links import valid_https
from priveopdf.text_layout import (
    Style,
    apply_spans,
    correction_spans,
    correction_style,
    reset_selection_style,
)
from priveopdf.ui.components import PrimaryButton, SecondaryButton, job_result_message
from priveopdf.ui.components.annotation_bar import MENUS, AnnotationBar
from priveopdf.ui.components.edit_tool import EditOverlay, EditTool
from priveopdf.ui.components.inline_text import InlineText
from priveopdf.ui.components.isolated_pdf_view import IsolatedPdfView
from priveopdf.ui.components.original_line import OriginalLine
from priveopdf.ui.components.pdf_input import open_dialog_directory
from priveopdf.ui.components.text_preview import TextPreview
from priveopdf.ui.components.tool_flow import job_error_message, page_count_text
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SIZES, SPACING
from priveopdf.ui.tool_pages.viewer_tool_page import ViewerToolPage, _identity
from priveopdf.workers.document_inspection_runner import QtDocumentInspectionRunner
from priveopdf.workers.job_runner import QtJobRunner


class _Paragraph(QPlainTextEdit):
    focused = Signal()
    imagePasted = Signal(object)

    def canInsertFromMimeData(self, source) -> bool:
        return source.hasImage() or super().canInsertFromMimeData(source)

    def insertFromMimeData(self, source) -> None:
        if source.hasImage():
            self.imagePasted.emit(source.imageData())
        else:
            super().insertFromMimeData(source)

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.focused.emit()

    def __init__(self) -> None:
        super().__init__()
        self.setTabChangesFocus(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setMaximumHeight(self.fontMetrics().lineSpacing() * 4)

    def text(self) -> str:
        # Oversize input is refused, never truncated to a valid correction.
        if self.document().characterCount() > 2 * MAX_REPLACEMENT + 1:
            return ""
        return self.toPlainText()

    def setText(self, value: str, spans: tuple[TextSpan, ...] = ()) -> None:
        # Avoid exposing a transient empty passage to page tracking.
        with QSignalBlocker(self):
            self.clear()
            self.setCurrentCharFormat(QTextCharFormat())
        self.setPlainText(value)
        if spans:
            apply_spans(self.document(), spans)
            self.document().clearUndoRedoStacks()

    def apply_breaks(self, wrapped: str) -> None:
        # Change only line separators. Replacing the document would lose formatting.
        original = self.toPlainText()
        pos = offset = 0
        breaks = []
        for ch in wrapped:
            if original[pos : pos + 1] == ch:
                pos += 1
                offset += 2 if ord(ch) > 0xFFFF else 1
            elif ch == "\n":
                count = int(original[pos : pos + 1] == " ")
                breaks.append((offset, count))
                offset += count
                pos += count
            else:
                raise ValueError("inconsistent reflow")
        if pos != len(original):
            raise ValueError("inconsistent reflow")
        cursor = self.textCursor()
        cursor.beginEditBlock()
        for start, count in reversed(breaks):
            cursor.setPosition(start)
            cursor.setPosition(start + count, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertBlock()
        cursor.endEditBlock()


class EditPdfPage(ViewerToolPage):
    objects_requested = Signal(object, int)
    annotation_next = Signal(object, int, str)
    resume_refused = Signal()
    SPEC_KEY = "edit_pdf"
    OPERATION = OperationType.EDIT_PDF
    READY_STATUS_KEY = "edit.ready"
    FRESH_BLOCKER_KEY = "watermark.required.fresh"
    ALLOW_UNSIGNED_COPY = False

    def _build_settings(self, layout: QVBoxLayout) -> None:
        self._next_step: tuple[Path, int, str] | None = None
        self._start_page = 0
        self._start_merged = False
        self._quick = AnnotationBar()
        self._quick.requested.connect(self._quick_action)
        self._table_menu = self._quick.buttons["table"].menu()
        self._table_menu.aboutToShow.connect(self._sync_table_menu)
        self.page_count_ready.connect(self._initial_position)
        self.job_completed.connect(self._continue_after_save)
        self._tool = EditTool(self._view.sheet_size)
        self._overlay = EditOverlay(self._tool)
        self._view.add_overlay(self._overlay)
        self._view.set_active_tool(self._tool)
        self._mode = QComboBox()
        for kind in (*KINDS, *IMAGE_KINDS, "link", "select", "replace_text"):
            self._mode.addItem("", kind)
        layout.addWidget(self._mode)
        self._link_kind = QComboBox()
        self._link_kind.addItems(["", ""])
        self._link_url = QLineEdit()
        # One extra character so pasting a long URL can never create a truncated link.
        self._link_url.setMaxLength(513)
        self._link_url.setInputMethodHints(
            Qt.InputMethodHint.ImhUrlCharactersOnly
            | Qt.InputMethodHint.ImhSensitiveData
            | Qt.InputMethodHint.ImhNoPredictiveText
        )
        self._link_page = QSpinBox()
        self._link_page.setRange(1, 1)
        self._link_page.setKeyboardTracking(False)
        self._link_help = QLabel()
        self._link_help.setWordWrap(True)
        self._link_help.setObjectName("HelpText")
        for field in (self._link_kind, self._link_url, self._link_page, self._link_help):
            layout.addWidget(field)
        self._proof = TextPreview(self, self._document)
        self._proof.finished.connect(self._proof_ready)
        self._proof_view: IsolatedPdfView | None = None
        self._replace_page = QSpinBox()
        self._replace_page.setRange(1, 1)
        self._replace_page.valueChanged.connect(self._select_text_page)
        self._view.pageNavigator().currentPageChanged.connect(self._follow_text_page)
        self._view.text_selected.connect(self._selected_passage)
        self._line_target: tuple[int, ...] = ()
        self._reflow: tuple[float, ...] = ()
        self._find_text = _Paragraph()
        self._new_text = _Paragraph()
        self._last_paragraph = self._new_text
        self._pinned_passage = False
        self._pending: list[TextChange] = []
        self._draft_change: TextChange | None = None
        self._corrections = QComboBox()
        self._corrections.activated.connect(self._jump_correction)
        self._keep_change = SecondaryButton()
        self._keep_change.clicked.connect(self._keep_text)
        self._revise_change = SecondaryButton()
        self._revise_change.clicked.connect(self._revise_text)
        self._delete_change = SecondaryButton()
        self._delete_change.clicked.connect(self._delete_text)
        self._face = QComboBox()
        for name in ("", *TEXT_FONTS):
            self._face.addItem(name, name)
        self._point_size = QSpinBox()
        self._point_size.setRange(0, 72)
        self._color = QComboBox()
        for name in ("", *INKS):
            self._color.addItem("", name)
        self._correction_base = ("", 0, "")
        self._face.currentIndexChanged.connect(lambda: self._format_correction("family"))
        self._point_size.valueChanged.connect(lambda: self._format_correction("size"))
        self._color.currentIndexChanged.connect(lambda: self._format_correction("ink"))
        self._new_text.selectionChanged.connect(self._show_correction_style)
        self._new_text.cursorPositionChanged.connect(self._show_correction_style)
        self._remove_passage = SecondaryButton()
        self._remove_passage.clicked.connect(self._toggle_removal)
        self._text_preview = SecondaryButton()
        self._text_preview.clicked.connect(self._check_text)
        self._compare_text = SecondaryButton()
        self._compare_text.clicked.connect(self._toggle_proof)
        self._annotate_corrected = SecondaryButton()
        self._annotate_corrected.clicked.connect(lambda: self._quick_action("text"))
        self._text_controls = (
            self._replace_page,
            self._find_text,
            self._new_text,
            self._face,
            self._point_size,
            self._color,
            self._text_preview,
            self._keep_change,
        )
        layout.addWidget(self._corrections)
        row = QHBoxLayout()
        row.addWidget(self._revise_change)
        row.addWidget(self._delete_change)
        layout.addLayout(row)
        layout.addWidget(self._replace_page)
        self._before_label = QLabel()
        self._after_label = QLabel()
        for label, field in (
            (self._before_label, self._find_text),
            (self._after_label, self._new_text),
        ):
            label.setBuddy(field)
            label.setWordWrap(True)
            layout.addWidget(label)
            layout.addWidget(field)
            field.imagePasted.connect(self._insert_image)
            field.focused.connect(lambda field=field: self._remember_paragraph(field))
            field.document().undoAvailable.connect(self._update_history)
            field.document().redoAvailable.connect(self._update_history)
        layout.addWidget(self._text_preview)
        layout.addWidget(self._remove_passage)
        layout.addWidget(self._compare_text)
        layout.addWidget(self._annotate_corrected)
        layout.addWidget(self._keep_change)
        self._import_image = SecondaryButton()
        self._import_image.clicked.connect(self._choose_image)
        layout.addWidget(self._import_image)
        runner = self._asset_runner = QtDocumentInspectionRunner(
            self, artwork=True, timeout_seconds=12
        )
        runner.finished.connect(self._image_ready)
        self.destroyed.connect(lambda: runner.shutdown())
        self._loading: tuple[int, ...] | None = None
        self._inline = InlineText(self._view, self._tool)
        self._inline.changed.connect(self._inline_changed)
        self._inline.tableMenuRequested.connect(self._table_menu.popup)
        self._inline.editor.cursorPositionChanged.connect(self._typing_help)
        self._original_line = OriginalLine(self._view, self._inline, layout, self._new_text)
        self._original_line.picked.connect(self._open_line)
        self._original_line.preview.connect(self._text_preview.click)
        self._original_line.escape.connect(self._cancel_line)
        self._find_text.textChanged.connect(self._forget_line)
        for entry in (self._find_text, self._new_text):
            entry.textChanged.connect(self._text_changed)
        self._zoom = QComboBox()
        self._zoom.activated.connect(self._apply_zoom)
        self._view.zoomFactorChanged.connect(self._show_zoom)
        self._size = QSpinBox()
        self._size.setKeyboardTracking(False)
        self._family = QComboBox()
        self._family.addItems(list(FAMILIES))
        self._family.addItems(
            [
                name
                for name in QFontDatabase.families()
                if name not in FAMILIES and not QFontDatabase.isPrivateFamily(name)
            ]
        )
        self._family.setMaxVisibleItems(14)
        for index in range(len(FAMILIES), self._family.count()):
            local = self._family.itemText(index)
            self._face.addItem(local, text_face(local, False, False))
        self._face.setMaxVisibleItems(14)
        self._face.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._face.setMinimumContentsLength(12)
        self._inline.styleChanged.connect(self._show_style)
        self._styles: dict[str, QToolButton] = {}
        self._style_keys: dict[str, QShortcut] = {}
        for key, shortcut in (("bold", "Ctrl+B"), ("italic", "Ctrl+I"), ("underline", "Ctrl+U")):
            button = QToolButton()
            button.setCheckable(True)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            command = QShortcut(QKeySequence(shortcut), self)
            command.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            command.setAutoRepeat(False)
            command.activated.connect(button.toggle)
            self._style_keys[key] = command
            button.toggled.connect(self._style)
            self._styles[key] = button
        self._ink = QComboBox()
        for key in INKS:
            self._ink.addItem("", key)
        self._place = SecondaryButton()
        self._place.clicked.connect(self._place_at_center)
        layout.addWidget(self._place)
        self._import_marks = SecondaryButton()
        self._import_marks.clicked.connect(self._read_annotations)
        self._annotation_request: int | None = None
        self._annotation_page = -1
        self._existing = QComboBox()
        self._existing.activated.connect(self._adopt_annotation)
        self._document.resultReady.connect(self._annotations_ready)
        layout.addWidget(self._import_marks)
        self._objects = SecondaryButton()
        self._objects.clicked.connect(self.request_objects)
        layout.addWidget(self._objects)
        layout.addWidget(self._existing)
        self._marks = QComboBox()
        layout.addWidget(self._marks)
        self._undo = QToolButton()
        self._redo = QToolButton()
        self._quick.install_tools(
            self._undo, self._redo, self._zoom, self._family, self._size, self._styles, self._ink
        )
        self._quick.install_correction_tools(self._face, self._point_size, self._color)
        self._point_size.setKeyboardTracking(False)
        self._remove = SecondaryButton()
        self._erase_original = SecondaryButton()
        self._erase_original.clicked.connect(
            lambda: self._inline.finish() and self._tool.erase_selected()
        )
        layout.addWidget(self._erase_original)
        layout.addWidget(self._remove)
        self._flatten = QCheckBox()
        self._flatten.toggled.connect(self._settings_changed)
        self._auto = QCheckBox()
        self._auto.toggled.connect(self._toggle_drafts)
        self._draft_status = QLabel()
        self._draft_status.setTextFormat(Qt.TextFormat.PlainText)
        self._draft_status.setObjectName("HelpText")
        self._draft_status.setWordWrap(True)
        self._draft_status.hide()
        self._draft_folder: Path | None = None
        self._drafts: list[tuple[Path, tuple[int, ...]]] = []
        self._draft_id = 0
        self._draft_page = 0
        self._draft_active: Path | None = None
        self._draft_dirty = False
        self._resume: tuple[EditorInput, str] | None = None
        self._input_reference = ""
        self._owned_pdf: Path | None = None
        self._input_task: InputTask | None = None
        self._input_timer = QTimer(self)
        self._input_timer.setSingleShot(True)
        self._input_timer.setInterval(600)
        self._input_timer.timeout.connect(self._capture_input)
        # Moving the caret changes the recovery point, not the PDF preview.
        self._inline.editor.cursorPositionChanged.connect(self._caret_moved)
        self._new_text.cursorPositionChanged.connect(self._caret_moved)
        self.page_count_ready.connect(self._resume_input)
        self._source_check.changed.connect(self._resume_input)
        self._draft_runner = QtJobRunner(self)
        self._draft_runner.finished.connect(self._draft_finished)
        self._draft_timer = QTimer(self)
        self._draft_timer.setSingleShot(True)
        self._draft_timer.setInterval(1800)
        self._draft_timer.timeout.connect(self._save_draft)
        self._flatten.toggled.connect(self._schedule_draft)
        self._tool.edited.connect(self._schedule_draft)
        self._help = QLabel()
        self._help.setObjectName("HelpText")
        self._help.setWordWrap(True)
        layout.addStretch()
        self._syncing = False
        self._invalid_text = False
        self._mode.activated.connect(self._choose)
        self._link_kind.currentIndexChanged.connect(self._link_changed)
        self._link_url.textChanged.connect(self._link_changed)
        self._link_page.valueChanged.connect(self._link_changed)
        self._family.currentIndexChanged.connect(self._style)
        self._ink.activated.connect(self._style)
        self._size.valueChanged.connect(self._style)
        self._marks.activated.connect(self._pick)
        self._undo.clicked.connect(lambda: self._history(False))
        self._redo.clicked.connect(lambda: self._history(True))
        self._remove.clicked.connect(lambda: self._inline.finish() and self._tool.remove())
        self._tool.edited.connect(self._edited)
        self._tool.picked.connect(self._sync_selection)
        self._tool.write_requested.connect(self._inline.start)
        self._inline.editor.undoAvailable.connect(self._update_history)
        self._inline.editor.redoAvailable.connect(self._update_history)
        for seq, handler in (
            ("Ctrl+S", self._action_bar.request_action),
            ("Ctrl+O", self._input_panel.browse),
            ("Ctrl+Shift+S", self._output.choose_destination),
            ("Ctrl+K", lambda: self._quick_action("link")),
            ("Ctrl+Shift+E", lambda: self._quick_action("replace_text")),
        ):
            key = QShortcut(QKeySequence(seq), self)
            key.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            key.setAutoRepeat(False)
            key.activated.connect(handler)
        self._tool.invalid.connect(self._show_problem)
        for shortcut, slot in (
            ("Ctrl+Z", lambda: self._history(False)),
            ("Ctrl+Shift+Z", lambda: self._history(True)),
            ("Ctrl+Y", lambda: self._history(True)),
            ("Delete", self._tool.erase_selected),
        ):
            command = QShortcut(QKeySequence(shortcut), self._view)
            command.setContext(Qt.ShortcutContext.WidgetShortcut)
            command.activated.connect(slot)
        for shortcut, delta in (
            ("Left", (-1, 0)),
            ("Right", (1, 0)),
            ("Up", (0, -1)),
            ("Down", (0, 1)),
        ):
            command = QShortcut(QKeySequence(shortcut), self._view)
            command.setContext(Qt.ShortcutContext.WidgetShortcut)
            command.activated.connect(lambda delta=delta: self._tool.shift(*delta))
            resize = QShortcut(QKeySequence("Shift+" + shortcut), self._view)
            resize.setContext(Qt.ShortcutContext.WidgetShortcut)
            resize.activated.connect(lambda delta=delta: self._tool.resize_selected(*delta))

    def _install_layout(self, viewer_panel: QWidget) -> None:
        # Reuse the same job, destination, progress and result as every other tool.
        # Only the editing surface takes the whole window while this page is active.
        self._description_label.setParent(self)
        self._description_label.hide()
        self._output_panel.setParent(self)
        self._output_panel.hide()
        self._input_status.setObjectName("EditorFileName")
        self._input_status.setTextFormat(Qt.TextFormat.PlainText)
        self._input_status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._menus = QMenuBar()
        self._menus.setNativeMenuBar(False)
        self._menus.setObjectName("EditorMenus")
        self._menus.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        header = QHBoxLayout()
        header.addWidget(self._back_button)
        title = QVBoxLayout()
        title.setSpacing(0)
        title.addWidget(self._input_status)
        title.addWidget(self._menus)
        header.addLayout(title, 1)
        self._sheet = QSpinBox()
        self._sheet.setKeyboardTracking(False)
        self._sheet.valueChanged.connect(self._jump_sheet)
        self._view.pageNavigator().currentPageChanged.connect(self._sync_sheet)
        header.addWidget(self._sheet)
        jump = QShortcut(QKeySequence("Ctrl+G"), self)
        jump.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        jump.activated.connect(self._focus_sheet)
        header.addWidget(self._action_bar)
        self._options_scroll = QScrollArea()
        self._options_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._options_scroll.setWidgetResizable(True)
        self._options_scroll.setWidget(self._settings_panel)
        self._options_scroll.setFixedWidth(SIZES["tool_side_column"] + SPACING["lg"])
        self._options_scroll.hide()
        self._options_requested = False
        self._viewer_layout.setContentsMargins(0, 0, 0, 0)
        self._viewer_layout.setSpacing(0)
        self._status_label.hide()
        self._view.setObjectName("WritingDesk")
        self._view.setFrameShape(QFrame.Shape.NoFrame)
        self._view.setMinimumWidth(SPACING["xxxl"] * 4)
        cols = QHBoxLayout()
        cols.setSpacing(SPACING["sm"])
        cols.addWidget(viewer_panel, 1)
        cols.addWidget(self._options_scroll)
        self._desk = viewer_panel
        self._output.set_compact()
        self._footer = QWidget()
        footer = QHBoxLayout(self._footer)
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(SPACING["lg"])
        footer.addWidget(self._flatten)
        footer.addWidget(self._output, 1)
        self._empty_source = QWidget()
        empty = QVBoxLayout(self._empty_source)
        empty.addStretch()
        empty.addWidget(self._input_panel)
        empty.addStretch()
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(SPACING["md"], SPACING["sm"], SPACING["md"], SPACING["sm"])
        layout.setSpacing(SPACING["xs"])
        layout.addLayout(header)
        layout.addWidget(self._source_check)
        layout.addWidget(self._quick)
        layout.addWidget(self._empty_source, 1)
        layout.addLayout(cols, 1)
        layout.addWidget(self._help)
        layout.addWidget(self._draft_status)
        self._action_bar.place_feedback_in(layout)
        layout.addWidget(self._footer)
        self._auto.setParent(self._settings_panel)
        self._auto.hide()
        outer = QScrollArea()
        outer.setFrameShape(QFrame.Shape.NoFrame)
        outer.setWidgetResizable(True)
        outer.setWidget(content)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(outer)
        self._view.setZoomMode(IsolatedPdfView.ZoomMode.Custom)
        self._view.setZoomFactor(1.25)

    def _build_menus(self, locale: Locale) -> None:
        for old in self._menus.actions():
            if menu := old.menu():
                menu.deleteLater()
        self._menus.clear()
        file = self._menus.addMenu(tr("edit.file_menu", locale))
        file.addAction(tr("pdf_input.change_pdf", locale), self._input_panel.browse)
        file.addAction(
            tr(self._spec.action_button_key, locale) + "\tCtrl+S", self._action_bar.request_action
        )
        file.addAction(
            tr("edit.save_as", locale) + "\tCtrl+Shift+S", self._output.choose_destination
        )
        file.addSeparator()
        self._draft_action = file.addAction(tr("edit.auto", locale))
        self._draft_action.setCheckable(True)
        self._draft_action.setChecked(self._auto.isChecked())
        self._draft_action.setToolTip(tr("edit.auto.choose", locale))
        self._draft_action.triggered.connect(self._auto.click)
        self._auto.toggled.connect(self._draft_action.setChecked)
        edit = self._menus.addMenu(tr("edit.edit_menu", locale))
        edit.addAction(tr("edit.undo", locale) + "\tCtrl+Z", self._undo.click)
        edit.addAction(tr("edit.redo", locale) + "\tCtrl+Y", self._redo.click)
        edit.addSeparator()
        insert = self._menus.addMenu(tr("edit.insert_menu", locale))
        for key, label in (
            ("text", "edit.text"),
            ("image", "annotate.image"),
            ("link", "annotate.link"),
            ("pen", "annotate.pen"),
            ("highlight", "annotate.highlight"),
            *MENUS["other"],
            *MENUS["sign"],
        ):
            target = edit if key in ("objects", "replace_text", "select") else insert
            suffix = {"link": "\tCtrl+K", "replace_text": "\tCtrl+Shift+E"}
            title = tr(label, locale) + suffix.get(key, "")
            target.addAction(title, lambda checked=False, k=key: self._quick_action(k))
        edit.addAction(tr("edit.import_marks", locale), lambda: self._quick_action("existing"))
        edit.addAction(tr("edit.remove", locale), lambda: self._quick_action("remove"))
        edit.addAction(tr("edit.paste_image", locale) + "\tCtrl+V", self._paste_image)
        fmt = self._menus.addMenu(tr("edit.format_menu", locale))
        for action in ("left", "center", "right", "justify", "bullet"):
            fmt.addAction(
                tr("edit." + action, locale), lambda checked=False, k=action: self._paragraph(k)
            )
        spacing = fmt.addMenu(tr("edit.spacing", locale))
        for percent in (100, 115, 130, 150, 200):
            spacing.addAction(
                f"{percent} %", lambda checked=False, v=percent: self._paragraph(str(v))
            )
        self._table_menu.setTitle(tr("edit.table", locale))
        insert.addMenu(self._table_menu)
        view = self._menus.addMenu(tr("edit.view_menu", locale))
        view.addAction(tr("viewer.page_number.accessible", locale) + "\tCtrl+G", self._focus_sheet)
        view.addAction(tr("edit.panel", locale), self._toggle_panel)
        for key in ("fit_page", "fit_width"):
            view.addAction(
                tr("viewer." + key, locale),
                lambda checked=False, k=key: self._apply_zoom(self._zoom.findData(k)),
            )
        insert.addSeparator()
        insert.addAction(tr("edit.center_text", locale), self._center_text)

    def _paste_image(self) -> None:
        self._insert_image(QApplication.clipboard().image())

    def _insert_image(self, image: object) -> None:
        if not self._page_count or not self._mode.isEnabled():
            return
        if self._tool.mode == "replace_text":
            if not self._proof.ready:
                self._action_bar.show_error(tr("edit.replace_check", self._locale))
                return
            self._quick_action("text")
        if self._tool.mode != "replace_text":
            self._inline.paste_image(image)

    def _paragraph(self, action: str) -> None:
        if not self._inline.active():
            self._center_text()
        self._inline.format_paragraph(action)

    def _in_table(self) -> bool:
        return self._inline.active() and self._inline.editor.textCursor().currentTable() is not None

    def _sync_table_menu(self) -> None:
        in_table = self._in_table()
        for item in self._table_menu.actions():
            if item.data() == "table_insert":
                item.setEnabled(not in_table)
            elif item.data() == "table_fit":
                item.setEnabled(
                    self._inline.has_table()
                    if self._inline.active()
                    else self._tool.selected_table()
                )
            elif item.data() != "table_paste":
                item.setEnabled(in_table)

    def _table(self, action: str) -> None:
        if not self._page_count or not self._mode.isEnabled():
            return
        if action not in ("paste", "insert"):
            if action == "fit" and not self._inline.active() and self._tool.selected_table():
                self._inline.resume(self._tool.index)
            if self._inline.active():
                self._inline.table(action)
            return
        dimensions = self._table_dimensions() if action == "insert" else None
        if action == "insert" and dimensions is None:
            return
        if not self._inline.active() and self._tool.mode not in TEXT_KINDS:
            self._quick_action("text")
            if self._tool.mode != "text":
                return
        if dimensions is None:
            self._inline.paste_cells(QApplication.clipboard().text())
        else:
            self._inline.table("insert", *dimensions)

    def _table_dimensions(self) -> tuple[int, int] | None:
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("edit.table", self._locale))
        layout = QFormLayout(dialog)
        layout.setSpacing(SPACING["sm"])
        rows, columns = QSpinBox(), QSpinBox()
        for field, key in ((rows, "rows"), (columns, "columns")):
            field.setRange(1, 100)
            field.setButtonSymbols(QSpinBox.ButtonSymbols.PlusMinus)
            field.setValue(3)
            field.setAccessibleName(tr("edit." + key, self._locale))
            layout.addRow(field.accessibleName(), field)
        buttons = QHBoxLayout()
        cancel = SecondaryButton(tr("button.cancel", self._locale))
        cancel.clicked.connect(dialog.reject)
        insert = PrimaryButton(tr("edit.table_create", self._locale))
        insert.setDefault(True)
        insert.clicked.connect(dialog.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(insert)
        layout.addRow(buttons)
        rows.setFocus()
        rows.selectAll()
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        result = (rows.value(), columns.value()) if accepted else None
        dialog.deleteLater()
        return result

    def _show_style(self, style: Style) -> None:
        family, bold, italic = face_parts(style.font)
        syncing = self._syncing
        self._syncing = True
        try:
            self._family.setCurrentText(family)
            self._styles["bold"].setChecked(bold)
            self._styles["italic"].setChecked(italic)
            self._styles["underline"].setChecked(style.underline)
            self._size.setValue(style.size)
            self._ink.setCurrentIndex(self._ink.findData(style.ink))
        finally:
            self._syncing = syncing

    def _center_text(self) -> None:
        if not self._page_count or not self._inline.finish():
            return
        self._quick_action("text")
        if self._tool.mode != "text":
            return
        number = self._view.pageNavigator().currentPage()
        dim = self._view.sheet_size(number)
        pos = (dim.width() / 2, dim.height() / 2)
        self._view.pageNavigator().jump(number)
        self._inline.start(number, pos, pos)

    def _toggle_panel(self) -> None:
        show = self._options_scroll.isHidden()
        if not show:
            if self._tool.mode == "replace_text":
                self._quick_action("select")
                if self._tool.mode == "replace_text":
                    return
            if not self._link_kind.isHidden():
                self._quick_action("text")
            self._clear_imports()
        self._options_requested = show
        self._update_action_state()

    def _visible_paper(self) -> IsolatedPdfView:
        return (
            self._view if not self._proof_view or self._proof_view.isHidden() else self._proof_view
        )

    def _sync_sheet(self) -> None:
        paper = self._visible_paper()
        total = paper.sheet_count()
        with QSignalBlocker(self._sheet):
            self._sheet.setPrefix(tr("viewer.page_number.prefix", self._locale))
            self._sheet.setSuffix(f" / {total}")
            self._sheet.setRange(1, max(1, total))
            self._sheet.setValue(paper.pageNavigator().currentPage() + 1)
            self._sheet.setAccessibleName(tr("viewer.page_number.accessible", self._locale))
            hint = tr("viewer.page_number.tooltip", self._locale, total=total) + " (Ctrl+G)"
            self._sheet.setToolTip(hint)
            self._sheet.setAccessibleDescription(hint)
            self._sheet.setVisible(total > 1)
        if self._input_path and self._page_count:
            label = self._ready_status_text(self._input_path)
            if total > self._page_count:
                label += " → " + page_count_text(total, self._locale)
            self._input_status.setText(label)

    def _jump_sheet(self, value: int) -> None:
        self._visible_paper().pageNavigator().jump(value - 1)

    def _focus_sheet(self) -> None:
        if self._sheet.isVisible() and self._sheet.isEnabled():
            self._sheet.setFocus()
            self._sheet.selectAll()

    def _apply_zoom(self, idx: int) -> None:
        mode = self._zoom.itemData(idx)
        view = self._visible_paper()
        number = view.pageNavigator().currentPage()
        if mode in ("fit_width", "fit_page"):
            view.setZoomMode(
                view.ZoomMode.FitToWidth if mode == "fit_width" else view.ZoomMode.FitInView
            )
        elif isinstance(mode, int):
            view.setZoomMode(view.ZoomMode.Custom)
            view.setZoomFactor(mode / 100)
        view.pageNavigator().jump(number)
        self._show_zoom(view.zoomFactor())
        if self._inline.active():
            self._inline.editor.setFocus()
        elif self._original_line.active():
            self._new_text.setFocus()

    def _show_zoom(self, factor: float) -> None:
        # Show the real zoom, including Ctrl+wheel and fit-to-page values.
        percent = round(factor * 100)
        idx = self._zoom.findData(percent)
        if idx < 0:
            idx = 0
            self._zoom.setItemText(0, f"{percent} %")
        self._zoom.setCurrentIndex(idx)

    def _remember_paragraph(self, field: _Paragraph) -> None:
        self._last_paragraph = field
        self._update_history()

    def _history_field(self):
        if self._tool.mode == "replace_text":
            return self._last_paragraph
        return self._inline.editor if self._inline.active() else None

    def _history(self, redo: bool) -> None:
        editor = self._history_field()
        if editor is not None:
            editor.redo() if redo else editor.undo()
            editor.setFocus()
        else:
            self._tool.redo() if redo else self._tool.undo()

    def _update_history(self) -> None:
        editor = self._history_field()
        if editor is not None:
            doc = editor.document()
            self._undo.setEnabled(doc.isUndoAvailable())
            self._redo.setEnabled(doc.isRedoAvailable())
        else:
            self._undo.setEnabled(bool(self._tool.undo_stack))
            self._redo.setEnabled(bool(self._tool.redo_stack))

    def _typing_help(self) -> None:
        if self._inline.active():
            if self._in_table() or self._inline.table_overflow():
                self._show_problem("edit.table_help")
            else:
                self._show_problem("edit.flow" if self._inline.flow.parts else "edit.typing")

    def _inline_changed(self) -> None:
        if self._inline.active():
            self._typing_help()
        else:
            self._sync_selection()
        self._update_history()
        self._settings_changed()
        self._schedule_draft()

    def _marks_for_output(self) -> tuple[Mark, ...]:
        marks = self._tool.marks
        if self._inline.active():
            current = self._inline.candidate()
            index = self._inline.index
            if current is None and index >= 0 and marks[index].origin is not None:
                current = replace(marks[index], removed=True)
            written = () if current is None else (current,)
            marks = (
                (*marks, *written) if index < 0 else (*marks[:index], *written, *marks[index + 1 :])
            )
            if marks:
                check_marks(marks)
        return marks

    def _start(self) -> None:
        if self._inline.finish():
            super()._start()

    def confirm_discard(self, key: str = "edit.confirm_leave") -> bool:
        pending = (
            (self._inline.active() and bool(self._inline.editor.toPlainText()))
            or self._tool.marks
            or self._pending
            or self._has_passage()
        )
        if not pending or self._action_bar.result_pdf() is not None:
            return True
        if self._job_runner.is_running() or not self._confirm_loss(key):
            return False
        self._reset_settings()
        return True

    def _confirm_loss(self, key: str) -> bool:
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("annotate.title", self._locale))
        dialog.setText(tr(key, self._locale))
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
        return dialog.exec() == QMessageBox.StandardButton.Discard

    def _handle_files(self, paths: list[Path]) -> None:
        if paths and self.confirm_discard("edit.unsaved"):
            super()._handle_files(paths)

    def begin_annotation(self, page_index: int) -> None:
        self._start_page = page_index
        self._start_merged = not self._page_count
        if self._page_count:
            self._initial_position(self._input_path, self._page_count)
        if not self._tool.marks and self._tool.mode != "replace_text":
            self._flatten.setChecked(True)
            self._quick_action("text")

    def _initial_position(self, _path: object, count: int) -> None:
        if self.isVisible():
            self._view.setFocus()
        if self._start_page:
            self._view.pageNavigator().jump(min(self._start_page, count - 1))
            self._start_page = 0
        if self._start_merged:
            self._start_merged = False
            self._flatten.setChecked(True)

    def _quick_action(self, action: str) -> None:
        if action.startswith("table_"):
            self._table(action.removeprefix("table_"))
            return
        if not self._mode.isEnabled() or not self._inline.finish():
            return
        if action in ("certificate", "delete_object", "objects"):
            self._continue_edit(action)
            return
        if action == "remove":
            self._tool.erase_selected()
            return
        if action == "existing":
            if self._tool.mode == "replace_text":
                self._choose(self._mode.findData("select"))
                if self._tool.mode != "select":
                    return
            self._options_requested = True
            self._update_action_state()
            self._options_scroll.ensureWidgetVisible(self._import_marks)
            self._import_marks.click()
            return
        if action != "select":
            self._options_requested = False
            self._clear_imports()
        if action == "link":
            self.draw_link()
        else:
            index = self._mode.findData(action)
            if index < 0:
                return
            self._choose(index)
        if self._tool.mode != action:
            return
        self._options_scroll.verticalScrollBar().setValue(0)
        if action == "link":
            (self._link_page if self._link_kind.currentIndex() else self._link_url).setFocus()
        elif action in IMAGE_KINDS and self._page_count:
            self._choose_image()
        elif action == "replace_text":
            (self._new_text if self._original_line.active() else self._find_text).setFocus()
        elif action != "link":
            self._view.setFocus()

    def _continue_edit(self, action: str) -> None:
        source = self._input_path
        number = max(1, self._view.pageNavigator().currentPage() + 1)
        if not source:
            if action == "objects":
                self.objects_requested.emit(None, 1)
            else:
                self._input_panel.setFocus()
            return
        if self._source_blocker():
            self._action_bar.show_error(self._source_blocker())
            return
        if not self._inline.finish():
            return
        saved = self._action_bar.result_pdf()
        if saved is not None:
            self.annotation_next.emit(saved, number, action)
            return
        if self._tool.marks or self._pending or self._has_passage():
            blocker = self._blocker()
            if blocker:
                self._action_bar.show_error(blocker)
                return
            dialog = QMessageBox(self)
            dialog.setWindowTitle(tr("annotate.title", self._locale))
            dialog.setTextFormat(Qt.TextFormat.PlainText)
            dialog.setText(tr("annotate.save_first", self._locale))
            dialog.setInformativeText(str(self._output.path()))
            dialog.setStandardButtons(
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel
            )
            dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if (
                dialog.exec() == QMessageBox.StandardButton.Save
                and self._input_path == source
                and not self._blocker()
            ):
                self._next_step = (source, number, action)
                self._start()
                if not self._job_runner.is_running():
                    self._next_step = None
            return
        self.annotation_next.emit(source, number, action)

    def _continue_after_save(self, result: JobResult) -> None:
        if result.success:
            self._forget_recovery()
        step, self._next_step = self._next_step, None
        if step and result.success and self.isVisible() and self._input_path == step[0]:
            path = self._action_bar.result_pdf()
            if path is not None:
                self.annotation_next.emit(path, step[1], step[2])

    def _place_at_center(self) -> None:
        if self._page_count:
            before = len(self._tool.marks)
            self._tool.place(self._view.pageNavigator().currentPage())
            if len(self._tool.marks) > before:
                self._view.setFocus()

    def request_objects(self) -> None:
        if self._objects.isEnabled():
            self._continue_edit("objects")

    def _set_settings_texts(self, locale: Locale) -> None:
        self._quick.set_locale(locale)
        self._build_menus(locale)
        self._zoom.clear()
        self._zoom.addItem(tr("viewer.fit_menu", locale))
        for value in (50, 75, 90, 100, 110, 125, 150, 175, 200, 300, 400):
            self._zoom.addItem(f"{value} %", value)
        for fit in ("fit_width", "fit_page"):
            self._zoom.addItem(tr("viewer." + fit, locale), fit)
        self._zoom.setAccessibleName(tr("viewer.zoom_value.accessible", locale))
        self._zoom.setToolTip(self._zoom.accessibleName())
        self._show_zoom(self._view.zoomFactor())
        self._inline.editor.setAccessibleName(tr("edit.label", locale))
        self._objects.setText(tr("objects.title", locale))
        self._objects.setToolTip(tr("edit.separate", locale))
        self._objects.setAccessibleDescription(self._objects.toolTip())
        for combo in (self._mode, self._ink):
            for index in range(combo.count()):
                combo.setItemText(index, tr(f"edit.{combo.itemData(index)}", locale))
        for key, btn in (("undo", self._undo), ("redo", self._redo), ("remove", self._remove)):
            name = tr(f"edit.{key}", locale)
            btn.setAccessibleName(name)
            btn.setToolTip(name)
            if key == "remove":
                btn.setText(name)
        for key, field in (
            ("mode", self._mode),
            ("ink", self._ink),
            ("marks", self._marks),
            ("size", self._size),
        ):
            field.setAccessibleName(tr(f"edit.{key}", locale))
        for field, key in (
            (self._face, "font"),
            (self._point_size, "size"),
            (self._color, "ink"),
            (self._corrections, "changes"),
        ):
            field.setAccessibleName(tr("edit." + key, locale))
        self._face.setItemText(0, tr("edit.source_font", locale))
        self._color.setItemText(0, tr("edit.source_ink", locale))
        for i in range(1, self._color.count()):
            self._color.setItemText(i, tr("edit." + self._color.itemData(i), locale))
        self._point_size.setSpecialValueText(tr("edit.source_size", locale))
        self._point_size.setSuffix(tr("edit.units", locale))
        self._keep_change.setText(tr("edit.keep_change", locale))
        self._annotate_corrected.setText(tr("edit.continue_annotating", locale))
        self._revise_change.setText(tr("edit.revise", locale))
        self._delete_change.setText(tr("edit.remove", locale))
        self._refresh_corrections()
        self._before_label.setText(tr("edit.find_text", locale))
        self._after_label.setText(tr("edit.new_text", locale))
        self._replace_page.setPrefix(tr("viewer.page_number.prefix", locale))
        self._replace_page.setAccessibleName(tr("viewer.page_number.accessible", locale))
        for entry, key in ((self._find_text, "edit.find_text"), (self._new_text, "edit.new_text")):
            entry.setPlaceholderText(tr(key, locale))
            entry.setAccessibleName(tr(key, locale))
        if self._proof_view is not None:
            self._proof_view.set_locale(locale)
        self._import_marks.setText(tr("edit.import_marks", locale))
        self._erase_original.setText(tr("edit.erase_original", locale))
        self._existing.setAccessibleName(tr("edit.import_marks", locale))
        self._clear_imports()
        self._place.setText(tr("edit.place", locale))
        self._place.setAccessibleDescription(tr("edit.select_help", locale))
        self._flatten.setToolTip(tr("annotate.merge_help", locale))
        self._flatten.setAccessibleDescription(self._flatten.toolTip())
        self._link_kind.setItemText(0, tr("edit.link_web", locale))
        self._link_kind.setItemText(1, tr("edit.link_page", locale))
        self._link_kind.setAccessibleName(tr("edit.link_target", locale))
        self._link_url.setAccessibleName(tr("edit.link_web", locale))
        self._link_url.setPlaceholderText("https://…")
        self._link_url.setToolTip(tr("edit.link_invalid", locale))
        self._link_page.setAccessibleName(tr("edit.link_page", locale))
        self._link_page.setPrefix(tr("viewer.page_number.prefix", locale))
        self._auto.setText(tr("edit.auto", locale))
        self._auto.setToolTip(tr("edit.auto.choose", locale))
        if self._draft_folder is not None:
            self._draft_notice("edit.auto.ready")
        self._import_image.setText(tr("edit.choose", locale))
        self._family.setAccessibleName(tr("edit.font", locale))
        for key, button in self._styles.items():
            name = tr("edit." + key, locale)
            shortcut = self._style_keys[key].key()
            button.setText(name[0])
            button.setAccessibleName(name)
            button.setToolTip(f"{name} ({shortcut.toString()})")
        self._size.setSuffix(tr("edit.units", locale))
        self._sync_selection()

    def _clear_imports(self) -> None:
        if self._annotation_request is not None:
            self._document.cancel_request(self._annotation_request)
            self._annotation_request = None
        self._existing.clear()
        self._existing.hide()

    def _read_annotations(self) -> None:
        if self._tool.mode == "replace_text" or not self._inline.finish():
            return
        self._options_requested = True
        if self._tool.probe is not None:
            self._tool.select(-1)
        self._clear_imports()
        if self._source_blocker() or self._source_check.has_signature():
            return
        self._annotation_page = self._view.pageNavigator().currentPage()
        if self._annotation_page >= self._document.pageCount():
            self._show_problem("edit.no_marks")
            return
        self._annotation_request = self._document.request(
            "editable_marks", page=self._annotation_page
        )
        self._show_problem("edit.loading_marks")
        self._update_action_state()

    def _annotations_ready(self, number: int, action: str, result: object) -> None:
        if action != "editable_marks" or number != self._annotation_request:
            return
        self._annotation_request = None
        self._update_action_state()
        if self._source_blocker() or self._source_check.has_signature():
            return
        if not isinstance(result, tuple) or any(
            not isinstance(m, Mark) or m.page != self._annotation_page for m in result
        ):
            self._show_problem("edit.import_error")
            return
        if not result:
            self._show_problem("edit.no_marks")
            return
        self._existing.addItem(tr("edit.available", self._locale, page=self._annotation_page + 1))
        for mark in result:
            self._existing.addItem(
                tr(
                    "edit.item",
                    self._locale,
                    n=mark.origin + 1,
                    page=mark.page + 1,
                    kind=tr("edit." + mark.kind, self._locale),
                ),
                mark,
            )
        self._existing.show()
        self._existing.setFocus()
        self._options_scroll.ensureWidgetVisible(self._existing)
        self._show_problem("edit.import_help")

    def _adopt_annotation(self, index: int) -> None:
        if self._tool.mode == "replace_text" or not self._inline.finish():
            return
        mark = self._existing.itemData(index)
        if (
            not isinstance(mark, Mark)
            or self._source_blocker()
            or self._source_check.has_signature()
        ):
            return
        self._tool.import_mark(mark)
        if self._tool.probe is not None:
            self._existing.setCurrentIndex(index)
        self._view.pageNavigator().jump(mark.page)
        self._view.setFocus()
        self._options_scroll.ensureWidgetVisible(self._erase_original)

    def _draft_notice(self, key: str) -> None:
        if self._draft_folder is None:
            self._draft_status.hide()
            return
        self._draft_status.setText(tr(key, self._locale, folder=self._draft_folder.name))
        self._reserve_lines(self._draft_status)
        self._draft_status.setToolTip(str(self._draft_folder))
        self._draft_status.show()

    def _toggle_drafts(self, enabled: bool) -> None:
        self._draft_timer.stop()
        if self._draft_folder is not None:
            self._retire_input()
            self._forget_verified()
            release_folder(self._draft_folder)
        self._draft_folder = None
        self._drafts.clear()
        self._draft_change = None
        self._draft_dirty = False
        self._draft_status.hide()
        if not enabled:
            if self._draft_runner.is_running():
                self._draft_runner.cancel()
            return
        source = self._input_path
        if source is None:
            self._auto.setChecked(False)
            return
        chosen = QFileDialog.getExistingDirectory(
            self, tr("edit.auto.choose", self._locale), str(source.parent)
        )
        if not chosen or source != self._input_path or not self._auto.isChecked():
            self._auto.setChecked(False)
            return
        try:
            # The drafts only accept a folder named without a link.
            parent = Path(chosen).resolve()
            self._draft_folder = Path(tempfile.mkdtemp(prefix="PriveoPDF-", dir=parent))
        except OSError:
            self._auto.setChecked(False)
            self._draft_status.setText(tr("edit.auto.error", self._locale))
            self._draft_status.show()
            return
        claim_folder(self._draft_folder)
        self._draft_notice("edit.auto.ready")
        self._schedule_draft()

    def _forget_verified(self) -> None:
        if self._owned_pdf:
            current = self._settings.editor_draft()
            if current and current[0] == self._owned_pdf:
                self._settings.forget_editor_draft()
            self._owned_pdf = None

    def _forget_recovery(self) -> None:
        """The copy is saved: nothing is left to recover at the next start."""
        self._retire_input()
        self._forget_verified()
        self._draft_active = None
        self._draft_timer.stop()

    def _caret_moved(self) -> None:
        if self._action_bar.result_pdf() is None:
            self._queue_input()

    def _retire_input(self) -> None:
        self._input_timer.stop()
        if self._input_task:
            self._input_task.obsolete = True
            self._input_task = None
        reference, self._input_reference = self._input_reference, ""
        if reference:
            self._settings.set_editor_input("", reference)
            discard_input(reference)

    def _queue_input(self) -> None:
        if self._draft_folder is None:
            return
        if not (
            self._tool.marks
            or self._pending
            or not self._find_text.document().isEmpty()
            or not self._new_text.document().isEmpty()
            or (self._inline.active() and not self._inline.blank())
        ):
            self._retire_input()
            return
        # Do not restart the clock on every keystroke. Even continuous typing is saved.
        if not self._input_timer.isActive():
            self._input_timer.start()
        self._draft_notice("edit.auto.wait")

    def _capture_input(self) -> None:
        if self._draft_folder is None or not self._input_path:
            return
        if self._input_task or self._source_check.is_checking():
            self._input_timer.start()
            return
        if self._source_blocker() or self._source_check.has_signature():
            self._draft_notice("edit.auto.error")
            return
        try:
            marks = self._marks_for_output()
            writing = self._inline.active() and not self._inline.blank()
            editing = self._tool.mode == "replace_text"
            inline = self._inline.index if self._inline.index >= 0 else len(marks) - 1
            state = EditorInput(
                self._input_path.resolve(),  # The entry names the file itself, not a link.
                self._loaded_identity,
                self._replace_page.value() - 1
                if editing
                else self._view.pageNavigator().currentPage(),
                self._flatten.isChecked(),
                marks,
                inline if writing else -1,
                self._inline.editor.textCursor().position()
                if writing
                else self._new_text.textCursor().position(),
                tuple(self._pending),
                self._find_text.toPlainText() if editing else "",
                self._new_text.toPlainText() if editing else "",
                *(self._correction_base if editing else ("", 0, "")),
                self._view.sheet_count() - self._document.pageCount(),
                self._line_target if editing else (),
                self._reflow if editing else (),
                correction_spans(self._new_text.document()) if editing else (),
            )
        except ValueError:
            self._draft_notice("edit.auto.error")
            return
        self._input_task = InputTask(self._draft_folder, state)
        self._input_task.start(self._input_saved)

    def _input_saved(self, task: InputTask, result: object) -> None:
        if self._input_task is not task:
            if isinstance(result, str):
                discard_input(result)
            return
        self._input_task = None
        previous = self._input_reference
        if (
            not isinstance(result, str)
            or self._source_blocker()
            or self._source_check.has_signature()
            or not self._settings.set_editor_input(result, previous)
        ):
            if isinstance(result, str):
                discard_input(result)
            self._draft_notice("edit.auto.error")
            return
        self._input_reference = result
        discard_input(previous)
        if not self._input_timer.isActive():
            self._draft_notice("edit.auto.input")

    def resume_input(self, state: EditorInput, reference: str) -> None:
        self._resume = state, reference
        self._resume_input()

    def _resume_input(self) -> None:
        if (
            not self._resume
            or not self._page_count
            or self._source_check.is_checking()
            or self.isHidden()
        ):
            return
        (state, reference), self._resume = self._resume, None
        folder = input_folder(reference)
        sheets = self._page_count + state.continuation_pages
        working = bool(
            self._tool.marks
            or self._inline.active()
            or self._auto.isChecked()
            or self._has_passage()
        )
        if (
            working
            or not folder
            or not self._settings.editor_input(lambda value: value == reference)
            or not claim_folder(folder)
            or self._loaded_identity != state.identity  # The same file, even through a link.
            or self._source_blocker()
            or self._source_check.has_signature()
            or state.page >= sheets
            or (state.continuation_pages and (sheets > 10000 or not state.marks))
            or ((state.original or state.replacement) and state.page >= self._page_count)
            or any(
                m.page >= (self._page_count if m.origin is not None else sheets)
                for m in state.marks
            )
            or any(c.page >= self._page_count for c in state.pending)
            or any(type(m.link) is int and m.link >= sheets for m in state.marks)
            or self._face.findData(state.font) < 0
        ):
            # Its file stays on disk. Kept as the latest entry, one that can never be
            # restored would hide the older work at every start.
            self._draft_status.setText(
                tr("edit.auto.lost", self._locale, folder=folder_name(reference))
            )
            self._reserve_lines(self._draft_status)
            self._draft_status.show()
            if not working:
                self._settings.set_editor_input("", reference)
                self.resume_refused.emit()
            return
        self._flatten.setChecked(state.flatten)
        if state.marks:
            self._tool._restore((state.marks, -1))
            if state.inline >= 0:
                self._view.pageNavigator().jump(state.page)
                self._inline.resume(state.inline, state.caret)
            elif not (state.original or state.replacement):
                self._quick_action("select")
        if state.inline < 0:
            self._view.pageNavigator().jump(min(state.page, self._view.sheet_count() - 1))
        self._pending = list(state.pending)
        if state.original or state.replacement or (state.pending and not state.marks):
            self._choose(self._mode.findData("replace_text"))
            self._refresh_corrections()
            self._replace_page.setValue(state.page + 1)
            self._correction_base = (state.font, state.size, state.ink)
            self._pinned_passage = bool(state.original)
            self._find_text.setText(state.original)
            self._line_target = state.target
            self._reflow = state.reflow
            self._new_text.setText(state.replacement, state.spans)
            self._show_correction_style()
            cursor = self._new_text.textCursor()
            cursor.setPosition(min(state.caret, self._new_text.document().characterCount() - 1))
            self._new_text.setTextCursor(cursor)
            self._new_text.setFocus()
            self._text_changed()
        # Continue only this interrupted opt-in session. A second crash must
        # still be recoverable, even if it occurs before the next keystroke.
        # The entry becomes the one of this page, which may delete it, only once shown.
        self._draft_folder, self._input_reference = folder, reference
        self._draft_id = time.time_ns()
        backup = self._settings.editor_draft()
        if backup and backup[0].parent == folder:
            self._owned_pdf = backup[0]
            prior = self._settings.editor_draft(previous=True)
            if prior and prior[0].parent == folder and prior[0] != backup[0]:
                self._drafts.append((prior[0], prior[1]))
            self._drafts.append((backup[0], backup[1]))
        with QSignalBlocker(self._auto):
            self._auto.setChecked(True)
        self._draft_action.setChecked(True)
        self._draft_notice("edit.auto.resumed")
        if state.pending and state.marks and not self._has_passage():
            # Verify stored corrections against the unchanged original again.
            self._check_text()

    def _schedule_draft(self) -> None:
        if self._draft_folder is None:
            return
        self._queue_input()
        self._draft_change = self._proof.change if self._proof.ready else None
        self._draft_dirty = bool(
            self._draft_change
            or (not self._pending and (self._tool.marks or self._inline.active()))
        )
        if self._draft_dirty:
            self._draft_timer.start()
            self._draft_notice("edit.auto.wait")
        else:
            self._draft_timer.stop()
            self._draft_active = None
            self._forget_verified()
            self._draft_notice("edit.auto.ready")

    def _save_draft(self) -> None:
        folder = self._draft_folder
        if not folder or not self._draft_dirty or not self._input_path:
            return
        if self._draft_runner.is_running() or self._job_runner.is_running():
            self._draft_timer.start()
            return
        self._draft_dirty = False
        # Save the last verified text or current marks, never an unverified entry.
        if self._source_blocker() or self._settings_blocker(draft=True):
            self._draft_notice("edit.auto.error")
            return
        self._draft_id += 1
        path = folder / f"PriveoPDF-{self._draft_id:04d}.pdf"
        try:
            job = JobRequest(
                self.OPERATION,
                (self._input_path,),
                folder,
                {
                    "output_path": path,
                    "source_identity": self._loaded_identity,
                    **self._edit_options(self._draft_change, flatten=False),
                },
            )
            self._draft_page = (
                self._replace_page.value() - 1
                if self._tool.mode == "replace_text"
                else max(0, self._view.pageNavigator().currentPage())
            )
            self._draft_active = path
            self._draft_runner.start(job)
        except (OSError, ValueError, TypeError):
            self._draft_notice("edit.auto.error")

    def _draft_finished(self, result: JobResult) -> None:
        path, self._draft_active = self._draft_active, None
        if not path or path.parent != self._draft_folder:
            return
        identity = _identity(path)
        if not result.success or result.output_files != (path,) or not identity:
            self._draft_notice("edit.auto.error")
            return
        previous = self._drafts[-1] if self._drafts else None
        recoverable = self._settings.remember_editor_draft(
            path,
            identity,
            self._draft_page,
            previous=previous if previous and previous[0] == self._owned_pdf else None,
        )
        if recoverable:
            self._owned_pdf = path
        self._drafts.append((path, identity))
        if len(self._drafts) > 2:
            old, original = self._drafts.pop(0)
            # Never discard a file changed or replaced outside this editing session.
            if _identity(old) == original and old not in (self._output.path(), self._input_path):
                try:
                    old.unlink()
                except OSError:
                    self._draft_notice("edit.auto.kept")
                    return
        if not recoverable:
            self._draft_notice("edit.auto.manual")
            return
        self._draft_notice("edit.auto.wait" if self._draft_dirty else "edit.auto.done")

    def _reset_settings(self) -> None:
        self._resume = None
        self._original_line.reset()
        self._inline.cancel()
        self._options_requested = False
        self._clear_imports()
        self._auto.setChecked(False)
        self._input_reference = ""
        self._draft_change = None
        self._draft_status.hide()
        self._clear_text()
        self._loading = None
        self._asset_runner.cancel()
        self._tool.clear()
        self._tool.ink = "black"
        self._tool.size = 18
        self._link_url.clear()
        self._link_page.setValue(1)
        self._link_kind.setCurrentIndex(0)
        self._flatten.setChecked(False)
        self._choose(0)

    def _choose_image(self) -> None:
        if self._asset_runner.is_running() or not self._page_count:
            return
        name, _ = QFileDialog.getOpenFileName(
            self,
            tr("edit.choose", self._locale),
            open_dialog_directory(self._settings),
            tr("edit.filter", self._locale),
        )
        if name:
            self._load_image(Path(name))

    def _load_image(self, path: Path) -> None:
        self._loading = self._loaded_identity
        self._tool.artwork = None
        self._asset_runner.start(path)
        self._show_problem("edit.loading")
        self._update_action_state()

    def _image_ready(self, result: object) -> None:
        if (
            self._loading is not None
            and self._loading == self._loaded_identity
            and self._tool.mode in IMAGE_KINDS
        ):
            try:
                self._tool.artwork = (
                    result if isinstance(result, Artwork) else Artwork.decode(result)
                )
            except ValueError:
                self._show_problem("edit.invalid_image")
            else:
                self._show_problem("edit." + self._tool.mode + "_help")
        self._loading = None
        self._update_action_state()

    def draw_link(self) -> None:
        if self._mode.isEnabled():
            self._choose(self._mode.findData("link"))

    def _sync_link(self, active: bool) -> None:
        internal = self._link_kind.currentIndex() == 1
        self._link_kind.setVisible(active)
        self._link_help.setVisible(active)
        if active:
            key = "edit.link_edit" if self._tool.mode == "select" else "edit.link_help"
            self._link_help.setText(tr(key, self._locale))
            self._reserve_lines(self._link_help)
        self._link_url.setVisible(active and not internal)
        self._link_page.setVisible(active and internal)
        url = self._link_url.text()
        self._tool.link = (
            self._link_page.value() - 1 if internal else (url if valid_https(url) else None)
        )

    def _link_changed(self) -> None:
        if self._syncing:
            return
        current = self._tool.selected()
        editing = self._tool.mode == "select" and current is not None and current.kind == "link"
        if not editing and self._tool.mode != "link":
            return
        self._sync_link(True)
        if editing and current is not None and self._tool.link is not None:
            self._tool.change(replace(current, link=self._tool.link))
        self._settings_changed()

    def draw_signature(self) -> None:
        if self._mode.isEnabled():
            self._choose(self._mode.findData("signature"))

    def _choose(self, index: int) -> None:
        if not self._inline.finish():
            self._mode.setCurrentIndex(self._mode.findData(self._tool.mode))
            return
        kind = str(self._mode.itemData(index))
        if kind != self._tool.mode and not self._original_line.active():
            self._original_line.reset()
        leaving = self._tool.mode == "replace_text" and kind != "replace_text"
        if leaving and not self._finish_passage():
            self._mode.setCurrentIndex(self._mode.findData("replace_text"))
            self._update_action_state()
            return
        self._tool.deactivated()
        previous = self._tool.mode
        self._tool.mode = kind
        if leaving:
            if self._proof.ready:
                self._view.show_verified_pages(self._proof.document)
                self._schedule_draft()
            elif self._pending:
                self._check_text()
            else:
                self._schedule_draft()
        if kind == "replace_text" and previous != kind:
            self._view.show_verified_pages()
            self._clear_imports()
            with QSignalBlocker(self._replace_page):
                self._replace_page.setRange(1, self._page_count or 1)
                self._replace_page.setValue(self._view.pageNavigator().currentPage() + 1)
        self._tool.artwork = None
        if kind == "select":
            selected = self._tool.index
            self._tool.select(selected if selected >= 0 else len(self._tool.marks) - 1)
            return
        mark = self._tool.selected()
        again = previous in TEXT_KINDS or (mark is not None and mark.kind in TEXT_KINDS)
        if kind != "text" or not again:
            self._tool.ink = {
                "highlight": "yellow",
                "cover": "white",
                "stamp": "red",
                "text": "black",
            }.get(kind, "blue")
            self._tool.size = 18 if kind in TEXT_KINDS else 2
        self._tool.text = ""
        self._tool.select(-1)
        self._settings_changed()

    def _pick(self, index: int) -> None:
        editing, count = self._inline.index + 1, len(self._tool.marks)
        if not self._inline.finish():
            return
        if len(self._tool.marks) < count and index >= editing:
            # The emptied text has left the list: the lines after it moved up.
            index = index - 1 if index > editing else 0
        if index == 0:
            self._tool.select(-1)
            return
        self._tool.mode = "select"
        self._tool.select(index - 1)
        mark = self._tool.selected()
        if mark:
            self._view.pageNavigator().jump(mark.page)
            self._view.setFocus()

    def _show_correction_style(self) -> None:
        if self._tool.mode != "replace_text":
            return
        current = self._new_text.currentCharFormat()
        style = correction_style(current)
        family, bold, italic = face_parts(style.font)
        face, size, ink = self._correction_base
        if self._new_text.textCursor().hasSelection():
            if current.fontFamilies():
                face = text_face(family, False, False)
            size, ink = style.size or size, style.ink or ink
        for key, enabled in (("bold", bold), ("italic", italic), ("underline", style.underline)):
            with QSignalBlocker(self._styles[key]):
                self._styles[key].setChecked(enabled)
        with (
            QSignalBlocker(self._face),
            QSignalBlocker(self._point_size),
            QSignalBlocker(self._color),
        ):
            self._face.setCurrentIndex(self._face.findData(face))
            self._point_size.setValue(size)
            self._color.setCurrentIndex(self._color.findData(ink))

    def _format_correction(self, key: str) -> None:
        editor = self._new_text
        cursor = editor.textCursor()
        face, size, ink = (
            self._face.currentData(),
            self._point_size.value(),
            self._color.currentData(),
        )
        if not cursor.hasSelection() and key not in self._styles:
            self._correction_base = (face, size, ink)
            self._text_changed()
            return
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.Document)
        if not cursor.hasSelection():
            return
        if key in ("family", "size", "ink") and not {"family": face, "size": size, "ink": ink}[key]:
            reset_selection_style(cursor, key)
        elif key == "family":
            style = Style(face, 1, "black", False)
            fmt = style.format("family")
            _, bold, italic = face_parts(face)
            if bold:
                fmt.merge(style.format("bold"))
            if italic:
                fmt.merge(style.format("italic"))
            cursor.mergeCharFormat(fmt)
        elif key in ("size", "ink"):
            cursor.mergeCharFormat(Style("Helvetica", size, ink, False).format(key))
        else:
            enabled = self._styles[key].isChecked()
            font = text_face("Helvetica", key == "bold" and enabled, key == "italic" and enabled)
            cursor.mergeCharFormat(
                Style(font, 1, "black", key == "underline" and enabled).format(key)
            )
        editor.setFocus()
        self._show_correction_style()

    def _style(self) -> None:
        if self._syncing:
            return
        tool = self._tool
        if tool.mode == "replace_text":
            for name, button in self._styles.items():
                if self.sender() is button:
                    self._format_correction(name)
            return
        tool.ink = str(self._ink.currentData())
        tool.size = self._size.value()
        tool.font = text_face(
            self._family.currentText(),
            self._styles["bold"].isChecked(),
            self._styles["italic"].isChecked(),
        )
        tool.underline = self._styles["underline"].isChecked()
        if self._inline.active():
            source = self.sender()
            fields = {"family": self._family, "size": self._size, "ink": self._ink, **self._styles}
            field = next((k for k, v in fields.items() if v is source), "")
            self._inline.refresh_style(field)
            return
        current = tool.selected()
        self._invalid_text = False
        if (
            current is not None
            and not current.removed
            and tool.probe is None
            and tool.mode == "select"
        ):
            try:
                updated = replace(current, size=tool.size, ink=tool.ink)
                if current.kind in TEXT_KINDS:
                    updated = replace(updated, font=tool.font, underline=tool.underline)
                tool.change(updated)
            except ValueError:
                self._invalid_text = True
        self._settings_changed()

    def _sync_selection(self) -> None:
        self._syncing = True
        tool = self._tool
        current = tool.selected()
        editing = tool.mode == "select"
        if current and editing:
            tool.text = current.text
            tool.size = current.size
            tool.ink = current.ink
            if current.kind == "link":
                if isinstance(current.link, str):
                    self._link_kind.setCurrentIndex(0)
                    if self._link_url.text() != current.link:
                        self._link_url.setText(current.link)
                elif type(current.link) is int:
                    self._link_kind.setCurrentIndex(1)
                    self._link_page.setValue(current.link + 1)
            if current.kind in TEXT_KINDS:
                tool.font = current.font
                tool.underline = current.underline
        kind = current.kind if editing and current else tool.mode
        removed = current is not None and current.removed
        if removed or tool.probe is not None:
            kind = "select"
        self._sync_link(kind == "link")
        self._invalid_text = False
        self._flatten.setText(
            tr(
                "edit.flatten_links"
                if any(m.kind == "link" for m in tool.marks)
                else "annotate.merge",
                self._locale,
            )
        )
        self._mode.setCurrentIndex(self._mode.findData(tool.mode))
        self._marks.clear()
        self._marks.addItem(tr("edit.list", self._locale, count=len(tool.marks)))
        for i, mark in enumerate(tool.marks, 1):
            self._marks.addItem(
                tr(
                    "edit.item",
                    self._locale,
                    n=i,
                    page=mark.page + 1,
                    kind=tr(
                        "edit.removed", self._locale, kind=tr("edit." + mark.kind, self._locale)
                    )
                    if mark.removed
                    else tr("edit." + mark.kind, self._locale),
                )
            )
        self._marks.setCurrentIndex(tool.index + 1)
        self._marks.setEnabled(bool(tool.marks))
        replacing = kind == "replace_text"
        self._import_marks.setVisible(not replacing)
        self._objects.setVisible(not replacing)
        if tool.probe is None and self._existing.count():
            self._existing.setCurrentIndex(0)
        self._existing.setVisible(not replacing and self._existing.count() > 0)
        imported = current is not None and current.origin is not None
        self._remove.setText(tr("edit.restore" if imported else "edit.remove", self._locale))
        for widget in self._text_controls:
            widget.setVisible(replacing)
        self._refresh_corrections()
        for widget in (
            self._marks,
            self._flatten,
            self._remove,
        ):
            widget.setVisible(not replacing)
        if tool.probe is not None and not tool.marks:
            self._marks.hide()
        self._place.setVisible(
            not replacing and not editing and kind not in (*FREEHAND, *TEXT_KINDS)
        )
        self._import_image.setVisible(not editing and kind in IMAGE_KINDS)
        self._family.setEnabled(kind in TEXT_KINDS)
        family, bold, italic = face_parts(tool.font)
        self._family.setCurrentText(family)
        for key, button in self._styles.items():
            button.setEnabled(replacing or kind in TEXT_KINDS)
            self._style_keys[key].setEnabled(replacing or kind in TEXT_KINDS)
        self._styles["bold"].setChecked(bold)
        self._styles["italic"].setChecked(italic)
        self._styles["underline"].setChecked(tool.underline)
        if replacing:
            self._show_correction_style()
        self._ink.setCurrentIndex(self._ink.findData(tool.ink))
        self._ink.setEnabled(kind not in ("cover", "link", "select", "replace_text", *IMAGE_KINDS))
        self._size.setEnabled(kind in (*TEXT_KINDS, *FREEHAND, "arrow", "box", "oval"))
        self._size.setRange(5, 72) if kind in TEXT_KINDS else self._size.setRange(1, 16)
        self._size.setValue(tool.size)
        self._update_history()
        self._erase_original.setVisible(not replacing and imported and not removed)
        self._remove.setVisible(not replacing and current is not None and tool.probe is None)
        self._remove.setEnabled(current is not None)
        hint = "edit.select_help" if editing else "edit.drag"
        if kind in ("cover", "signature", *IMAGE_KINDS):
            hint = f"edit.{kind}_help"
        elif kind in TEXT_KINDS and not editing:
            hint = "edit.click"
        if imported:
            hint = "edit.imported"
        if tool.probe is not None:
            hint = "edit.remove_only"
        if removed:
            hint = "edit.removal_help"
        if replacing:
            hint = "edit.replace_ready" if self._proof.ready else "edit.original_help"
            if self._proof.ready and self._removing_passage():
                hint = "edit.removal_preview"
        self._show_problem(hint)
        self._typing_help()
        self._syncing = False
        self._update_action_state()

    def _sync_replacements(self) -> None:
        hidden: dict[int, tuple[int, ...]] = {}
        for mark in self._tool.marks:
            if mark.origin is not None:
                hidden[mark.page] = (*hidden.get(mark.page, ()), mark.origin)
        self._view.set_replaced_annotations(hidden)
        if self._proof_view is not None:
            self._proof_view.set_replaced_annotations(hidden)

    def _edited(self) -> None:
        self._sync_replacements()
        tool = self._tool
        current = tool.selected()
        if current and current.kind not in FREEHAND and tool.mode != "select":
            tool.mode = "select"
            self._sync_selection()
        self._settings_changed()

    def _show_problem(self, key: str) -> None:
        self._help.setText(tr(key, self._locale))
        self._help.setAccessibleName(self._help.text())

    @staticmethod
    def _reserve_lines(label: QLabel) -> None:
        # The fixed-width settings column lives in an outer scroll area.
        # Reserve the wrapped height to prevent labels losing the last line.
        width = SIZES["tool_side_column"] - 2 * (SPACING["lg"] + SPACING["pixel"])
        label.setMinimumHeight(label.heightForWidth(width))

    def _settings_running(self, running: bool) -> None:
        self._import_image.setEnabled(
            bool(self._page_count) and not self._asset_runner.is_running()
        )
        running = running or self._asset_runner.is_running()
        super()._settings_running(running)
        self._link_page.setMaximum(min(self._view.sheet_count() or 1, 10000))
        self._place.setEnabled(
            bool(self._page_count)
            and not running
            and (self._tool.mode != "link" or self._tool.link is not None)
        )
        self._objects.setEnabled(not running and not self._proof.busy())
        self._import_marks.setEnabled(
            bool(self._page_count)
            and not running
            and self._annotation_request is None
            and not self._source_check.has_signature()
            and not self._source_check.is_checking()
        )
        self._auto.setEnabled(
            bool(self._page_count) and not running and not self._source_check.has_signature()
        )
        replacing = self._tool.mode == "replace_text"
        self._view.set_active_tool(None if running or replacing else self._tool)
        self._mode.setEnabled(not running and not self._proof.busy())
        self._flatten.setEnabled(not running)
        loaded = bool(self._page_count)
        self._quick.setEnabled(self._mode.isEnabled() and loaded)
        self._menus.setEnabled(self._quick.isEnabled())
        self._draft_action.setEnabled(self._auto.isEnabled())
        self._sync_sheet()
        self._sheet.setEnabled(self._quick.isEnabled())
        self._quick.setVisible(loaded)
        self._desk.setVisible(loaded)
        self._footer.setVisible(loaded)
        self._empty_source.setVisible(not loaded)
        self._input_status.setVisible(self._input_path is not None)
        self._action_button.setVisible(loaded)
        self._options_scroll.setVisible(
            loaded
            and (
                replacing
                or self._options_requested
                or not self._link_kind.isHidden()
                or not self._existing.isHidden()
            )
        )
        self._help.setVisible(loaded and not self._original_line.active())
        self._before_label.setVisible(replacing)
        show_after = replacing and not (self._proof.ready and self._removing_passage())
        self._after_label.setVisible(show_after and not self._original_line.active())
        if not self._original_line.active():
            self._new_text.setVisible(show_after)
        self._status_label.hide()
        self._compare_text.setVisible(replacing and self._proof.ready)
        self._text_preview.setVisible(replacing and not self._proof.ready)
        self._remove_passage.setVisible(replacing and bool(self._reflow and self._find_text.text()))
        self._annotate_corrected.setVisible(replacing and self._proof.ready)
        self._annotate_corrected.setEnabled(not running)
        self._compare_text.setEnabled(not running)
        self._compare_text.setText(
            tr("edit.show_after" if not self._view.isHidden() else "edit.show_before", self._locale)
        )
        self._quick.sync(
            self._tool.mode,
            (chosen := self._tool.selected()) is not None and not chosen.removed,
            self._import_marks.isEnabled(),
        )
        if replacing:
            self._replace_page.setMaximum(self._page_count or 1)
            busy = self._proof.busy()
            removal = self._removing_passage()
            erase_key = (
                "edit.remove_paragraph" if "\n" in self._find_text.text() else "edit.remove_line"
            )
            self._remove_passage.setText(
                tr("edit.undo_removal" if removal else erase_key, self._locale)
            )
            self._remove_passage.setEnabled(not running and not busy)
            preview_key = "edit.preview_removal" if removal else "edit.preview_text"
            self._new_text.setPlaceholderText(
                tr("edit.removal_label" if removal else "edit.new_text", self._locale)
            )
            label = tr("button.cancel" if busy else preview_key, self._locale)
            self._text_preview.setText(label)
            self._text_preview.setToolTip(label + " (Ctrl+Enter)")
            self._text_preview.setEnabled(busy or (not running and self._can_preview_text()))
            for control in (
                *self._text_controls[:6],
                self._corrections,
            ):
                control.setEnabled(not busy and not running)
            for control in (self._revise_change, self._delete_change):
                control.setEnabled(not busy and not running and not self._has_passage())
            self._keep_change.setEnabled(
                not busy
                and not running
                and self._proof.ready
                and self._proof.change == self._change()
                and bool(self._find_text.text())
            )
        self._view.setEnabled(not running and not self._proof.busy())

    def _settings_blocker(self, *, draft: bool = False) -> str:
        if self._source_check.has_signature():
            return tr("edit.signed", self._locale)
        if self._asset_runner.is_running():
            return tr("edit.loading", self._locale)
        if self._inline.table_overflow():
            return tr("edit.table_overflow", self._locale)
        if problem := self._tool.layout_problem():
            return tr(problem, self._locale)
        if (
            self._inline.flow.invalid
            or self._view.sheet_count() - self._document.pageCount() > 1000
        ):
            return tr("edit.too_small", self._locale)
        if any(m.kind == "logo" for m in self._tool.marks) and self._view.sheet_count() > 500:
            return tr("edit.logo_limit", self._locale)
        change = self._draft_change if draft else None
        if not draft and (self._pending or self._tool.mode == "replace_text"):
            if problem := self._text_blocker():
                return problem
            change = self._proof.change
        if not self._link_kind.isHidden() and self._tool.link is None:
            return tr("edit.link_invalid", self._locale)
        if self._invalid_text:
            return tr("edit.write_limit", self._locale)
        try:
            marks = self._marks_for_output()
        except ValueError:
            return tr("edit.write_limit", self._locale)
        if not marks and not change:
            return tr("edit.remove_only" if self._tool.probe else "edit.empty", self._locale)
        if any(not m.removed and m.kind in TEXT_KINDS and m.fit_text()[0] < 3 for m in marks):
            return tr("edit.too_small", self._locale)
        return ""

    def _text_blocker(self) -> str:
        if self._proof.busy():
            return tr("job.running", self._locale)
        if self._tool.mode != "replace_text" and not self._proof.ready:
            return tr("edit.recheck", self._locale)
        if self._change() is None:
            if self._original_line.active() and self._find_text.text() == self._new_text.text():
                return tr("edit.line_help", self._locale)
            return tr("edit.replace_required", self._locale)
        if not self._proof.ready or self._change() != self._proof.change:
            if self._removing_passage():
                return tr("edit.removal_hint", self._locale)
            key = "edit.line_help" if self._original_line.active() else "edit.replace_check"
            return tr(key, self._locale)
        return ""

    def _has_passage(self) -> bool:
        return not (self._find_text.document().isEmpty() and self._new_text.document().isEmpty())

    def _toggle_removal(self) -> None:
        if not self._reflow or not self._find_text.text() or self._proof.busy():
            return
        field = self._new_text
        if field.document().isEmpty():
            if field.document().isUndoAvailable():
                field.undo()
            if field.document().isEmpty():
                # A restored draft has no transient undo stack, and the last
                # Qt command may only have changed the empty block's format.
                field.insertPlainText(self._find_text.text())
            field.setFocus()
            return
        field.selectAll()
        field.textCursor().removeSelectedText()
        self._check_text()

    def _removing_passage(self) -> bool:
        return bool(self._reflow) and self._new_text.document().isEmpty()

    def _change(self) -> TextChange | None:
        if not self._has_passage():
            if self._pending:
                return replace(self._pending[-1], previous=tuple(self._pending[:-1]))
            return None
        page, original = self._replace_page.value() - 1, self._find_text.text()
        # A second edit of the same unique passage replaces the first correction.
        # Keep the checked item until the new one is accepted so Esc can restore it.
        previous = tuple(
            c
            for c in self._pending
            if c.page != page or c.original != original or c.target != self._line_target
        )
        try:
            if self._removing_passage():
                return TextChange(
                    page,
                    original,
                    "",
                    previous=previous,
                    target=self._line_target,
                    reflow=self._reflow,
                )
            replacement = self._new_text.text()
            if not replacement:
                return None
            return TextChange(
                page,
                original,
                replacement,
                *self._correction_base,
                previous,
                self._line_target,
                self._reflow,
                correction_spans(self._new_text.document()),
            )
        except ValueError:
            return None

    def _refresh_corrections(self) -> None:
        visible = bool(self._pending) and self._tool.mode == "replace_text"
        for widget in (self._corrections, self._revise_change, self._delete_change):
            widget.setVisible(visible)
        self._corrections.clear()
        for index, change in enumerate(self._pending, 1):
            self._corrections.addItem(
                tr("edit.correction", self._locale, n=index, page=change.page + 1)
            )
        self._corrections.setCurrentIndex(len(self._pending) - 1)

    def _jump_correction(self, index: int) -> None:
        if 0 <= index < len(self._pending):
            page = self._pending[index].page
            # Review a previous item without retargeting the passage being typed.
            if self._view.isHidden() and self._proof_view is not None:
                self._proof_view.pageNavigator().jump(page)
            else:
                navigator = self._view.pageNavigator()
                with QSignalBlocker(navigator):
                    navigator.jump(page)

    def _finish_passage(self) -> bool:
        """Keep a verified change when the user picks an annotation tool."""
        if self._proof.ready and self._proof.change == self._change():
            if self._has_passage():
                self._keep_text()
            elif self._view.isHidden():
                self._toggle_proof()
            return not self._has_passage()
        if self._has_passage():
            if not self._confirm_loss("edit.leave_passage"):
                return False
            self._cancel_line()
        return True

    def _keep_text(self) -> None:
        change = self._change()
        if (
            change is None
            or not self._proof.ready
            or self._proof.change != change
            or not self._find_text.text()
        ):
            return
        self._pending = [*change.previous, replace(change, previous=())]
        if self._view.isHidden():
            self._toggle_proof()
        self._pinned_passage = False
        self._line_target = ()
        self._reflow = ()
        with QSignalBlocker(self._find_text), QSignalBlocker(self._new_text):
            self._find_text.clear()
            self._new_text.setText("")
        self._correction_base = ("", 0, "")
        self._show_correction_style()
        self._refresh_corrections()
        self._queue_input()
        self._update_action_state()
        self._find_text.setFocus()

    def _delete_text(self) -> TextChange | None:
        index = self._corrections.currentIndex()
        if not 0 <= index < len(self._pending):
            return None
        change = self._pending.pop(index)
        self._refresh_corrections()
        self._text_changed()
        # Every cumulative preview included the removed correction. Never advertise
        # an older draft as recoverable until the new set has been checked.
        self._schedule_draft()
        return change

    def _revise_text(self) -> None:
        index = self._corrections.currentIndex()
        if not 0 <= index < len(self._pending) or self._has_passage():
            return
        # Keep the previous version until the revised passage passes verification.
        change = self._pending[index]
        self._find_text.setText(change.original)
        self._replace_page.setValue(change.page + 1)
        self._line_target = change.target
        self._reflow = change.reflow
        self._jump_correction(index)
        self._correction_base = (change.font, change.size, change.ink)
        self._pinned_passage = True
        self._new_text.setText(change.replacement, change.spans)
        self._show_correction_style()
        self._schedule_draft()
        self._new_text.setFocus()

    def _can_preview_text(self) -> bool:
        return (
            bool(self._input_path and self._page_count and self._loaded_identity)
            and not self._source_check.blocker_text()
            and not self._source_check.has_signature()
            and self._change() is not None
        )

    def _check_text(self) -> None:
        if self._proof.busy():
            self._text_changed()
            return
        change = self._change()
        if not self._can_preview_text() or change is None or self._input_path is None:
            return
        wrapped = self._original_line.wrap(
            change.original, change.replacement, change.font, change.size, change.reflow
        )
        if wrapped is None:
            self._action_bar.show_error(tr("edit.collision", self._locale))
            self._new_text.setFocus()
            return
        if wrapped != change.replacement:
            # Keep the exact breaks visible, undoable and present in the saved draft.
            try:
                self._new_text.apply_breaks(wrapped)
            except ValueError:
                self._action_bar.show_error(tr("edit.error.text_unverified", self._locale))
                return
            change = self._change()
            if not change:
                return
        self._original_line.reset()
        self._text_changed()
        try:
            self._proof.start(self._input_path, self._loaded_identity, change)
        except (OSError, ValueError):
            self._proof.clear()
            self._action_bar.show_error(tr("edit.error.text_unverified", self._locale))
        self._update_action_state()

    def _proof_ready(self, code: str) -> None:
        if self._tool.mode != "replace_text":
            if self._proof.ready:
                self._view.show_verified_pages(self._proof.document)
                self._schedule_draft()
            elif code and code != "user_cancelled":
                self._action_bar.show_error(job_error_message(code, self._locale, "edit"))
            self._update_action_state()
            return
        if self._proof.ready:
            if self._proof_view is None:
                preview = self._proof_view = IsolatedPdfView()
                preview.set_locale(self._locale)
                preview.setDocument(self._proof.document)
                preview.add_overlay(self._overlay)
                preview.pageNavigator().currentPageChanged.connect(self._sync_sheet)
                paste = QShortcut(QKeySequence.StandardKey.Paste, preview)
                paste.setContext(Qt.ShortcutContext.WidgetShortcut)
                paste.activated.connect(self._paste_image)
                preview.setZoomMode(IsolatedPdfView.ZoomMode.Custom)
                preview.setObjectName("WritingDesk")
                preview.setFrameShape(QFrame.Shape.NoFrame)
                preview.zoomFactorChanged.connect(self._show_zoom)
                preview.zoom_requested.connect(
                    lambda factor, anchor: preview.setZoomFactor(
                        preview.zoomFactor() * factor, anchor
                    )
                )
                self._viewer_layout.insertWidget(1, preview, 1)
            self._sync_replacements()
            self._toggle_proof()
            self._proof_view.set_continuation_pages(
                self._view.sheet_count() - self._document.pageCount()
            )
            if not self._proof_view.page_rect(self._replace_page.value() - 1).intersects(
                QRectF(self._proof_view.viewport().rect())
            ):
                self._proof_view.pageNavigator().jump(self._replace_page.value() - 1)
            self._schedule_draft()
            self._show_problem(
                "edit.removal_preview" if self._removing_passage() else "edit.replace_ready"
            )

        elif code and code != "user_cancelled":
            self._action_bar.show_error(job_error_message(code, self._locale, "edit"))
        self._update_action_state()

    def _toggle_proof(self) -> None:
        proof = self._proof_view
        if not self._proof.ready or proof is None:
            return
        before, after = (proof, self._view) if self._view.isHidden() else (self._view, proof)
        number = before.pageNavigator().currentPage()
        before.hide()
        after.show()
        after.setZoomMode(IsolatedPdfView.ZoomMode.Custom)
        after.setZoomFactor(before.zoomFactor())
        after.pageNavigator().jump(number)
        after.verticalScrollBar().setValue(before.verticalScrollBar().value())
        after.horizontalScrollBar().setValue(before.horizontalScrollBar().value())
        self._update_action_state()

    def _forget_line(self) -> None:
        self._line_target = ()
        self._reflow = ()
        self._original_line.reset()

    def _open_line(
        self, page: int, text: str, box: QRectF, fraction: float, target: tuple[int, ...] = ()
    ) -> None:
        if (
            not self._mode.isEnabled()
            or self._tool.mode not in ("text", "select", "replace_text")
            or self._view.isHidden()
            or self._source_blocker()
            or self._source_check.has_signature()
            or self._inline.editor.toPlainText()
            or self._has_passage()
            or not 0 <= page < (self._page_count or 0)
        ):
            return
        self._inline.cancel()
        self._quick_action("replace_text")
        if self._tool.mode != "replace_text":
            return
        with QSignalBlocker(self._replace_page):
            self._replace_page.setValue(page + 1)
        self._pinned_passage = True
        self._find_text.setText(text)
        self._line_target = target
        previous = next(
            (
                c
                for c in self._pending
                if c.page == page and c.original == text and c.target == target
            ),
            None,
        )
        if previous is not None:
            self._correction_base = (previous.font, previous.size, previous.ink)
        else:
            self._correction_base = ("", 0, "")
        self._new_text.setText(
            previous.replacement if previous is not None else text,
            previous.spans if previous is not None else (),
        )
        self._show_correction_style()
        self._original_line.begin(page, box, fraction)
        self._reflow = self._original_line.measurements()
        self._update_action_state()
        self._show_problem("edit.line_help")

    def _cancel_line(self) -> None:
        self._forget_line()
        with QSignalBlocker(self._find_text):
            self._find_text.clear()
        self._correction_base = ("", 0, "")
        self._new_text.setText("")
        self._show_correction_style()
        self._text_changed()
        self._queue_input()
        self._view.setFocus()

    def _selected_passage(self, page: int, text: str) -> None:
        if (
            self._tool.mode != "replace_text"
            or self._view.isHidden()
            or self._proof.busy()
            or not self._new_text.document().isEmpty()
            or not 0 <= page < (self._page_count or 0)
        ):
            return
        with QSignalBlocker(self._replace_page):
            self._replace_page.setValue(page + 1)
        self._pinned_passage = True
        self._find_text.setText(text)
        self._new_text.setFocus()

    def _follow_text_page(self, page: int) -> None:
        if (
            self._tool.mode != "replace_text"
            or self._view.isHidden()
            or self._proof.busy()
            or self._proof.ready
            or self._pinned_passage
            or not self._page_count
            or page >= self._page_count
            or self._replace_page.value() == page + 1
        ):
            return
        # Scrolling changes the edit target without jumping back to the page top.
        with QSignalBlocker(self._replace_page):
            self._replace_page.setValue(page + 1)
        self._text_changed()

    def _select_text_page(self, value: int) -> None:
        self._forget_line()
        self._text_changed()
        navigator = self._view.pageNavigator()
        with QSignalBlocker(navigator):
            navigator.jump(value - 1)

    def _clear_text(self) -> None:
        self._forget_line()
        self._pending.clear()
        self._refresh_corrections()
        self._correction_base = ("", 0, "")
        self._text_changed()
        self._find_text.clear()
        self._new_text.setText("")
        self._show_correction_style()

    def _text_changed(self) -> None:
        if not self._has_passage():
            self._pinned_passage = False
        self._view.show_verified_pages()
        self._proof.clear()
        last = self._draft_change
        if last and not last.replacement and replace(last, previous=()) not in self._pending:
            # The user has undone or replaced a verified removal. Neither a
            # pending timer nor a late worker may advertise it as recoverable.
            self._draft_active = None
            self._forget_verified()
            self._retire_input()
            self._schedule_draft()
        if self._tool.mode == "replace_text":
            self._update_history()
            self._show_correction_style()
            hint = "edit.line_help" if self._original_line.active() else "edit.original_help"
            self._show_problem("edit.removal_hint" if self._removing_passage() else hint)
            self._queue_input()
        if self._proof_view is not None:
            self._proof_view.hide()
            self._view.show()
            self._show_zoom(self._view.zoomFactor())
        if self._page_count:
            self._status_label.setText(tr(self.READY_STATUS_KEY, self._locale))
        self._settings_changed()

    def hideEvent(self, event: QHideEvent) -> None:
        if (
            self._tool.mode == "replace_text"
            and not event.spontaneous()
            and not self.window().isMinimized()
        ):
            saved = self._action_bar.result_pdf() is not None
            self._clear_text()
            if saved:
                self._forget_recovery()
        super().hideEvent(event)

    def _edit_options(self, change: TextChange | None, *, flatten: bool) -> dict[str, object]:
        options: dict[str, object] = {}
        if change:
            options["text_change"] = change
        if marks := self._marks_for_output():
            options.update(marks=marks, flatten=flatten)
            last = max(max(m.page, m.link if type(m.link) is int else -1) for m in marks)
            if last >= self._document.pageCount():
                options["continuation_pages"] = last + 1 - self._document.pageCount()
        return options

    def _job_options(self) -> dict[str, object]:
        change = self._proof.change if self._proof.ready else None
        if (self._pending or self._has_passage()) and (not change or change != self._change()):
            raise ValueError(tr("edit.recheck", self._locale))
        return self._edit_options(change, flatten=self._flatten.isChecked())

    def _result_message(self, result: JobResult) -> str:
        return job_result_message(result, self._locale, "edit")
