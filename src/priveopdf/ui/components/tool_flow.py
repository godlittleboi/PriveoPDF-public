"""Shared Output and Action/Result zones of the tool contract (docs/ux/UX_CONTRACT.md)."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QEvent, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QApplication,
    QBoxLayout,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.app_info import is_beta_runtime, is_dev_runtime
from priveopdf.app.settings import AppSettings
from priveopdf.domain.jobs import JobRequest, JobResult, OperationType
from priveopdf.ui.components.buttons import GhostButton, PrimaryButton, SecondaryButton
from priveopdf.ui.components.cards import ElidedLabel
from priveopdf.ui.components.feedback import ProgressOverlay, announce
from priveopdf.ui.components.guided_action_cue import GuidedActionCue, _app_reduce_motion
from priveopdf.ui.components.pdf_input import PdfInputPanel
from priveopdf.ui.components.source_check import SourceCheck
from priveopdf.ui.components.tool_preview import Stamp, ToolPreview
from priveopdf.ui.i18n import DEFAULT_LOCALE, TRANSLATIONS, Locale, tr
from priveopdf.ui.theme.tokens import SIZES, SPACING
from priveopdf.utils.secure_paths import portable_filename_stem, preview_stamp

FILE_EXTENSIONS = frozenset({".pdf", ".txt", ".odt", ".ods", ".odp", ".docx", ".xlsx", ".pptx"})
OutputTargetMode = Literal["file", "directory"]
MAX_OUTPUT_NAME_ATTEMPTS = 999
NEUTRAL_OUTPUT_STEM = "document"
# Path.exists raises on a lost share or a closed folder; os.path answers False.
_exists: Callable[[Path], bool] = os.path.exists
_is_dir: Callable[[str], bool] = os.path.isdir


def suggest_output_path(
    directory: Path,
    stem: str,
    suffix: str,
    *,
    exists: Callable[[Path], bool] = _exists,
    extension: str = ".pdf",
    neutral_names: bool = False,
) -> Path:
    """Return a numbered destination without replacing an existing file."""

    if extension not in FILE_EXTENSIONS:
        raise ValueError("unsupported output extension")

    # The engine refuses some names Linux allows (":", "?", length): propose a valid one.
    base = NEUTRAL_OUTPUT_STEM if neutral_names else f"{portable_filename_stem(stem)}{suffix}"
    candidate = directory / f"{base}{extension}"
    attempt = 2
    while exists(candidate) and attempt <= MAX_OUTPUT_NAME_ATTEMPTS:
        candidate = directory / f"{base}-{attempt}{extension}"
        attempt += 1
    return candidate


def documents_directory() -> Path:
    """Documents, else the home folder when it is missing or out of reach."""

    documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    return Path(documents) if _is_dir(documents) else Path.home()


def proposed_output_directory(source: Path, settings: AppSettings) -> Path:
    """Default output folder: the setting, else the source folder (UX contract, rule 4).

    In dev and Beta, a source under `dev_corpus` never gets its output proposed
    there (issue 311): Documents, else the home folder, is proposed instead.
    """

    configured = settings.default_output_dir()
    if configured is not None:
        return configured
    directory = source.parent
    if (is_dev_runtime() or is_beta_runtime()) and "dev_corpus" in directory.parts:
        return documents_directory()
    return directory


def output_suffix(tool_key: str, locale: Locale) -> str:
    return tr(f"output.suffix.{tool_key}", locale)


# L7 / E8: for these failures the main text names no system component; the code
# stays on its own copyable line for support.
TECHNICAL_DETAIL_CODES = frozenset(
    {
        "ocr_renderer_unavailable",
        "photocopy_renderer_unavailable",
        "render_memory_or_worker_failed",
        "render_memory_unavailable",
    }
)


def error_detail(code: str, locale: Locale) -> str:
    """`Technical detail: <code>` for the codes that need one, else ""."""

    return tr("job.error.detail", locale, code=code) if code in TECHNICAL_DETAIL_CODES else ""


def job_result_message(result: JobResult, locale: Locale, tool_key: str = "") -> str:
    """Localized one-line message for a job result, never the engine's own sentence."""

    if result.success:
        if len(result.output_files) == 1:
            return tr("job.success.file_created", locale, name=result.output_files[0].name)
        return tr("job.success.files_created", locale, count=len(result.output_files))
    return job_error_message(result.technical_detail, locale, tool_key)


def job_error_message(code: str, locale: Locale, tool_key: str = "") -> str:
    """Localize a failed preview or export without exposing input text or paths."""

    catalogue = TRANSLATIONS[DEFAULT_LOCALE]
    candidates = (f"{tool_key}.error.{code}", f"job.error.{code}") if code else ()
    message = tr("job.error.generic", locale)
    for key in (*candidates, f"{tool_key}.error.generic"):
        if key in catalogue:
            message = tr(key, locale)
            break
    detail = error_detail(code, locale)
    return f"{message}\n{detail}" if detail else message


def expected_output_pages(job: JobRequest, source_pages: int | None) -> int | None:
    """Pages of the single PDF a job will produce, when its request states them (L1)."""

    options = job.options
    operation = job.operation
    pages = options.get(
        "page_order" if operation is OperationType.REORDER_PAGES else "page_numbers"
    )
    numbers = pages if isinstance(pages, (list, tuple)) else ()
    if operation in (OperationType.EXTRACT_PAGES, OperationType.REORDER_PAGES):
        return len(numbers) or None
    if source_pages is None or source_pages <= 0:
        return None
    if operation is OperationType.REMOVE_PAGES:
        return source_pages - len(set(numbers)) or None
    if operation is OperationType.ROTATE_PAGES:
        return source_pages
    if operation is OperationType.INSERT_BLANK_PAGE:
        return source_pages + 1
    if operation is OperationType.INSERT_PDF_PAGES:
        return source_pages + len(numbers)
    return None


def page_count_text(count: int, locale: Locale) -> str:
    """ "1 page" / "12 pages" in the interface language, never "page(s)"."""

    key = "dashboard.ready.page_count_one" if count == 1 else "dashboard.ready.page_count_many"
    return tr(key, locale, count=count)


def format_bytes(count: int, locale: Locale) -> str:
    """Human size in the interface language: `512 octets`, `1,4 Mo`, `1.4 MB`."""

    units = ("size.bytes", "size.kib", "size.mib", "size.gib")
    value = float(count)
    index = 0
    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1
    return tr(units[index], locale, value=format_decimal(value, locale, 0 if index == 0 else 1))


def format_decimal(value: float, locale: Locale, digits: int = 1) -> str:
    text = f"{value:.{digits}f}"
    return text.replace(".", ",") if locale in {"fr", "es"} else text


class OutputTargetField(QWidget):
    """Output zone: a destination proposed as soon as a source exists, never overwritten.

    With `allow_replace`, a "Replace this PDF" box (unchecked for every new source)
    turns the destination into the source itself; the page confirms before running.
    """

    changed = Signal()

    def __init__(
        self,
        mode: OutputTargetMode = "file",
        locale: Locale = DEFAULT_LOCALE,
        parent: QWidget | None = None,
        *,
        allow_replace: bool = False,
        neutral_names: bool = False,
        extension: str = ".pdf",
    ) -> None:
        super().__init__(parent)
        if extension not in FILE_EXTENSIONS:
            raise ValueError("unsupported output extension")
        self._mode: OutputTargetMode = mode
        self._neutral_names = neutral_names
        self._extension = extension
        self._locale: Locale = locale
        self._path: Path | None = None
        self._base: tuple[Path, str, str] | None = None
        self._manual = False
        self._source: Path | None = None
        self._caption = QLabel()
        self._caption.setObjectName("HelpText")
        self._value = ElidedLabel()
        self._value.setObjectName("OutputFileName")
        self._change = SecondaryButton()
        self._change.clicked.connect(self._choose)
        self._replace = QCheckBox()
        self._replace.toggled.connect(self._replace_toggled)
        self._replace_help = QLabel()
        self._replace_help.setObjectName("HelpText")
        self._replace_help.setWordWrap(True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SPACING["sm"])
        row.addWidget(self._value, 1)
        row.addWidget(self._change)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING["xs"])
        layout.addWidget(self._caption)
        layout.addLayout(row)
        layout.addWidget(self._replace)
        layout.addWidget(self._replace_help)
        # Shown before it has a parent, a widget opens as a window of its own.
        self._replace.setVisible(allow_replace)
        self._replace_help.setVisible(allow_replace)
        self.set_locale(locale)

    def set_compact(self) -> None:
        """Keep the path and its change button on one line in the editor footer."""
        self._caption.hide()

    def choose_destination(self) -> None:
        if self._change.isEnabled():
            self._change.click()

    def set_mode(self, mode: OutputTargetMode, *, extension: str = ".pdf") -> None:
        """Switch a conversion destination between a folder and a text file."""

        if extension not in FILE_EXTENSIONS:
            raise ValueError("unsupported output extension")
        if (mode, extension) == (self._mode, self._extension):
            return
        self._mode = mode
        self._extension = extension
        self.clear()
        self.set_locale(self._locale)

    def neutral_stem(self) -> str | None:
        """Shared by the preview and worker request for multi-file outputs."""
        return NEUTRAL_OUTPUT_STEM if self._neutral_names else None

    def set_neutral_names(self, enabled: bool) -> None:
        """Refresh proposals while preserving chosen names, folders and replace mode."""
        if enabled == self._neutral_names:
            return
        self._neutral_names = enabled
        if self._mode == "directory":
            # The folder stays the same but file names and collisions change.
            self.changed.emit()
        elif not self._manual:
            self._apply_base()

    def path(self) -> Path | None:
        if self.replacing():
            return self._source
        return self._path

    def replacing(self) -> bool:
        return self._replace.isChecked() and self._source is not None

    def propose(
        self, directory: Path, stem: str, suffix: str, *, source: Path | None = None
    ) -> None:
        """Propose `<directory>/<stem><suffix>.pdf` (or `directory` in folder mode).

        A destination chosen by the user is kept until `clear()`. A new `source`
        always unchecks "Replace this PDF".
        """

        if source != self._source:
            self._source = source
            self.reset_replace()
        if self._manual:
            return
        self._base = (directory, stem, suffix)
        self._apply_base()

    def clear(self) -> None:
        self._manual = False
        self._base = None
        self._source = None
        self.reset_replace()
        self._set_path(None)

    def set_replacement_allowed(self, allowed: bool) -> None:
        """A copy-only operation cannot inherit the previous mode's choice."""
        if not allowed:
            self.reset_replace()
        self._replace.setVisible(allowed)
        self._replace_help.setVisible(allowed)

    def reset_replace(self) -> None:
        """Rule 5: replacing the original is never pre-selected."""

        self._replace.setChecked(False)

    def refresh(self) -> None:
        """Move to the next free name when the current destination was taken meanwhile."""

        if self._mode == "file" and self._path is not None and _exists(self._path):
            self._apply_base()

    def set_locale(self, locale: Locale) -> None:
        self._locale: Locale = locale
        caption = (
            "output.panel.destination_dir"
            if self._mode == "directory"
            else ("output.panel.destination")
        )
        self._caption.setText(tr(caption, locale))
        self._change.setText(tr("output.change", locale))
        self._change.setToolTip(tr(f"output.dialog.{self._mode}", locale))
        self._replace.setText(tr("output.replace_input", locale))
        self._render()

    def _apply_base(self) -> None:
        if self._base is None:
            return
        directory, stem, suffix = self._base
        if self._mode == "directory":
            self._set_path(directory)
            return
        self._set_path(
            suggest_output_path(
                directory,
                stem,
                suffix,
                extension=self._extension,
                neutral_names=self._neutral_names and not self._manual,
            )
        )

    def _choose(self) -> None:
        start = str(self._path) if self._path is not None else ""
        title = tr(f"output.dialog.{self._mode}", self._locale)
        if self._mode == "directory":
            selected = QFileDialog.getExistingDirectory(self, title, start)
            if selected:
                self._manual = True
                self._base = (Path(selected), "", "")
                self._apply_base()
            return
        selected, _ = QFileDialog.getSaveFileName(
            self,
            title,
            start,
            tr("output.filter.text", self._locale)
            if self._extension == ".txt"
            else f"{self._extension[1:].upper()} (*{self._extension})",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if selected:
            chosen = Path(selected)
            stem = chosen.stem if chosen.suffix.lower() == self._extension else chosen.name
            self._manual = True
            self._base = (chosen.parent, stem, "")
            self._apply_base()

    def _replace_toggled(self) -> None:
        self._render()
        self.changed.emit()

    def _set_path(self, path: Path | None) -> None:
        if path == self._path:
            return
        self._path = path
        self._render()
        self.changed.emit()

    def _render(self) -> None:
        shown = self.path()
        if shown is None:
            empty = "output.none_dir" if self._mode == "directory" else "output.none_file"
            self._value.setText(tr(empty, self._locale))
        else:
            self._value.setText(str(shown))
        replacing = self.replacing()
        self._change.setVisible(not replacing)
        self._change.setEnabled(self._base is not None)
        help_key = "output.replace_help" if replacing else "output.copy_help"
        self._replace_help.setText(tr(help_key, self._locale))


def open_output_folder_if_requested(settings: AppSettings, result: JobResult) -> None:
    """Setting « Après traitement » = open the output folder, for every tool (E1, L1)."""

    if settings.after_job_behavior() != "open_output_folder" or not result.output_files:
        return
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(result.output_files[0].parent)))


class ToolActionBar(QWidget):
    """Action zone: one primary button, its blocker, progress with cancel, then the result."""

    state_changed = Signal()
    returned = Signal()
    action_requested = Signal()
    cancel_requested = Signal()
    open_pdf_requested = Signal(object)
    continue_requested = Signal(object, str)

    def __init__(self, locale: Locale = DEFAULT_LOCALE, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._locale: Locale = locale
        self._action_key = ""
        self._blocker = ""
        self._running = False
        self._result: JobResult | None = None
        self._inspection_ok = False
        self._result_text = ""
        self._action = PrimaryButton()
        self._action.clicked.connect(self.request_action)
        self._blocker_label = QLabel()
        self._blocker_label.setObjectName("HelpText")
        self._blocker_label.setWordWrap(True)
        self._progress = ProgressOverlay()
        self._cancel = SecondaryButton()
        self._cancel.clicked.connect(self.cancel_requested.emit)
        self._result_label = QLabel()
        self._result_label.setObjectName("ResultText")
        self._result_label.setWordWrap(True)
        self._error_label = QLabel()
        self._error_label.setObjectName("ErrorText")
        self._error_label.setWordWrap(True)
        for label in (self._result_label, self._blocker_label, self._error_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
        # Rule 9: an error and its technical detail can be copied, also with the keyboard.
        self._error_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self._error_label.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._open_pdf = SecondaryButton()
        self._open_pdf.clicked.connect(self._request_open_pdf)
        self._open_folder = SecondaryButton()
        self._open_folder.clicked.connect(self._open_result_folder)
        # L2: "Continue with…" opens another tool on the produced PDF.
        self._continue = SecondaryButton()
        self._continue_menu = QMenu(self._continue)
        self._continue_menu.triggered.connect(self._continue_triggered)
        self._continue.setMenu(self._continue_menu)
        self._continue_entries: tuple[tuple[str, str], ...] = ()
        self._details = ""
        self._show_size = True
        self._page_count: int | None = None
        self._expected_pages: int | None = None
        # The one next logical step of every tool: its action button, as soon
        # as nothing blocks it and until a result is shown (every tool alike).
        self._cue = GuidedActionCue(self)

        cancel_row = QHBoxLayout()
        cancel_row.setContentsMargins(0, 0, 0, 0)
        cancel_row.addWidget(self._cancel)
        cancel_row.addStretch(1)
        self._result_actions = _ResultActions((self._open_pdf, self._open_folder, self._continue))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING["sm"])
        layout.addWidget(self._action)
        feedback = self._feedback = QVBoxLayout()
        feedback.setSpacing(SPACING["sm"])
        layout.addLayout(feedback)
        feedback.addWidget(self._blocker_label)
        feedback.addWidget(self._progress)
        feedback.addLayout(cancel_row)
        feedback.addWidget(self._result_label)
        feedback.addWidget(self._error_label)
        feedback.addWidget(self._result_actions)
        self.set_locale(locale)

    def event(self, event: QEvent) -> bool:
        handled = super().event(event)
        # The user may come back from the file manager, where the file that
        # blocked the action was removed.
        if event.type() in (QEvent.Type.WindowActivate, QEvent.Type.Show):
            self.returned.emit()
        return handled

    def place_feedback_in(self, destination: QVBoxLayout) -> None:
        """Keep the shared action in a document header, with feedback below the page."""
        layout = self.layout()
        if layout is not None:
            layout.removeItem(self._feedback)
        destination.addLayout(self._feedback)

    def action_button(self) -> PrimaryButton:
        return self._action

    def guided_cue(self) -> GuidedActionCue:
        """The highlight of the next step; the bar aims it at its own button."""
        return self._cue

    def set_action_text_key(self, key: str) -> None:
        self._action_key = key
        self._action.setText(tr(key, self._locale).upper())

    def set_blocker(self, text: str) -> None:
        """Empty text means ready; otherwise the action stays disabled with this reason."""

        self._blocker = text
        self._refresh()

    def set_running(self, message: str = "", *, expected_pages: int | None = None) -> None:
        """`expected_pages`: pages of the produced PDF, shown in the result (L1)."""

        self._running = True
        self._expected_pages = expected_pages
        self.clear_result()
        self._progress.show_message(message or tr("job.running", self._locale))
        announce(self, message or tr("job.running", self._locale))
        self._refresh()

    def set_progress(self, done: int, total: int, message: str = "") -> None:
        if self._running and total > 0:
            self._progress.show_progress(message or tr("job.running", self._locale), done, total)

    def finish(
        self,
        result: JobResult,
        message: str,
        *,
        page_count: int | None = None,
        show_size: bool = True,
    ) -> None:
        """Show the result in the page (L1): message, then size, pages and folder.

        `page_count` is the produced PDF's page count when the tool knows it;
        `show_size=False` when `message` already states the size (Compress).
        """

        self._running = False
        self._progress.hide_overlay()
        self._result = result
        self._inspection_ok = False
        self._result_text = message
        announce(self, message)
        self._page_count = page_count if page_count is not None else self._expected_pages
        self._show_size = show_size
        self._details = self._result_details()
        self._refresh()
        # The result replaces the button area: bring it into view on short windows.
        QTimer.singleShot(0, self, self._reveal)

    def finish_inspection(self, message: str, *, success: bool) -> None:
        """Complete a read-only check without creating a fictitious output or history entry."""
        self._running = False
        self._progress.hide_overlay()
        self._result = None
        self._inspection_ok = success
        self._result_text = message
        announce(self, message)
        self._details = ""
        self._refresh()
        QTimer.singleShot(0, self, self._reveal)

    def show_error(self, message: str) -> None:
        """Error raised before any job (invalid input): shown at the same place."""

        self._result = None
        self._inspection_ok = False
        self._result_text = message
        announce(self, message)
        self._details = ""
        self._refresh()

    def clear_result(self) -> None:
        self._result = None
        self._inspection_ok = False
        self._result_text = ""
        self._details = ""
        self._refresh()

    def set_continue_tools(self, entries: Sequence[tuple[str, str]]) -> None:
        """Tools offered by `Continue with…`, as (key, visible title), in home order."""

        self._continue_entries = tuple(entries)
        self._continue_menu.clear()
        for key, title in self._continue_entries:
            action = self._continue_menu.addAction(title)
            action.setData(key)
        self._refresh()

    def is_running(self) -> bool:
        return self._running

    def result_pdf(self) -> Path | None:
        result = self._result
        if result is None or not result.success or len(result.output_files) != 1:
            return None
        path = result.output_files[0]
        return path if path.suffix.lower() == ".pdf" and _exists(path) else None

    def set_locale(self, locale: Locale) -> None:
        self._locale: Locale = locale
        if self._action_key:
            self._action.setText(tr(self._action_key, locale).upper())
        self._action.setToolTip(tr("tool.action.shortcut", locale))
        self._cancel.setText(tr("button.cancel", locale))
        self._open_pdf.setText(tr("result.open_pdf", locale))
        self._open_folder.setText(tr("result.open_folder", locale))
        self._continue.setText(tr("result.continue_with", locale))
        self._details = self._result_details()
        self._refresh()

    def _refresh(self) -> None:
        busy = self._running
        self._action.setEnabled(not busy and not self._blocker)
        self._action.setAccessibleDescription(self._blocker)
        self._blocker_label.setText(self._blocker)
        self._blocker_label.setVisible(bool(self._blocker) and not busy)
        self._cancel.setVisible(busy)
        succeeded = self._inspection_ok or (self._result is not None and self._result.success)
        shown = "\n".join(part for part in (self._result_text, self._details) if part)
        self._result_label.setText(shown if succeeded else "")
        self._result_label.setVisible(succeeded and bool(self._result_text) and not busy)
        failed = not succeeded and bool(self._result_text)
        self._error_label.setText(self._result_text if failed else "")
        self._error_label.setVisible(failed and not busy)
        has_pdf = not busy and self.result_pdf() is not None
        has_files = not busy and succeeded and bool(self._result and self._result.output_files)
        self._open_pdf.setVisible(has_pdf)
        self._open_folder.setVisible(has_files)
        self._continue.setVisible(has_pdf and bool(self._continue_entries))
        self._result_actions.setVisible(has_files)
        self._result_actions.update_direction()
        ready = not busy and not self._blocker and not succeeded
        # "Reduce animations" can change without a theme change: read it at
        # every state update, as the pages did (Codex review).
        self._cue.set_reduce_motion(_app_reduce_motion())
        self._cue.set_target(self._action if ready else None)
        self.state_changed.emit()

    def _result_details(self) -> str:
        result = self._result
        if result is None or not result.success or not result.output_files:
            return ""
        folder = result.output_files[0].parent
        folder_text = tr(
            "job.success.details_folder", self._locale, folder=folder.name or str(folder)
        )
        if len(result.output_files) != 1:
            return folder_text
        parts: list[str] = []
        if self._show_size:
            with contextlib.suppress(OSError):
                parts.append(format_bytes(result.output_files[0].stat().st_size, self._locale))
        if self._page_count is not None and self._page_count > 0:
            parts.append(page_count_text(self._page_count, self._locale))
        parts.append(folder_text)
        return " · ".join(parts)

    def _continue_triggered(self, action: QAction) -> None:
        path = self.result_pdf()
        key = action.data()
        if path is not None and isinstance(key, str) and key:
            self.continue_requested.emit(path, key)

    def _reveal(self) -> None:
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, QScrollArea):
            parent = parent.parentWidget()
        if isinstance(parent, QScrollArea):
            target = self._result_actions if self._result_actions.isVisible() else self
            parent.ensureWidgetVisible(target, 0, SPACING["lg"])

    def request_action(self) -> None:
        """Click or Ctrl+Enter: emits only while the action is allowed."""

        # A click commits the number being typed by taking the focus; a shortcut does not.
        field = QApplication.focusWidget()
        if isinstance(field, QAbstractSpinBox):
            field.interpretText()
        if self._action.isEnabled():
            self.action_requested.emit()

    def _request_open_pdf(self) -> None:
        path = self.result_pdf()
        if path is not None:
            self.open_pdf_requested.emit(path)

    def _open_result_folder(self) -> None:
        result = self._result
        if result is None or not result.success or not result.output_files:
            return
        folder = result.output_files[0].parent
        if folder.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


class _ResultActions(QWidget):
    """Result buttons in one row, stacked when the column is too narrow (side column)."""

    def __init__(self, buttons: Sequence[QWidget], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._buttons = tuple(buttons)
        self._layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(SPACING["sm"])
        for button in self._buttons:
            self._layout.addWidget(button)
        self._layout.addStretch(1)

    def update_direction(self) -> None:
        visible = [button for button in self._buttons if not button.isHidden()]
        needed = sum(button.sizeHint().width() for button in visible)
        needed += self._layout.spacing() * max(0, len(visible) - 1)
        width = self.width() if self.width() > 0 else needed
        direction = (
            QBoxLayout.Direction.TopToBottom if needed > width else QBoxLayout.Direction.LeftToRight
        )
        if self._layout.direction() != direction:
            self._layout.setDirection(direction)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.update_direction()


def bind_tool_menu(page: QWidget, button: QWidget, menu: QMenu) -> None:
    """Keep text field and thumbnail menus, use the page menu elsewhere."""
    page.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    page.customContextMenuRequested.connect(lambda pos: menu.popup(page.mapToGlobal(pos)))
    shortcut = QShortcut(QKeySequence("Alt+M"), page)
    shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
    shortcut.setAutoRepeat(False)
    shortcut.activated.connect(lambda: menu.popup(button.mapToGlobal(button.rect().bottomLeft())))


class ToolNavigation(QFrame):
    """Sticky navigation for a tool with an action, using its actual controls."""

    def __init__(self, page: QWidget, back: QAbstractButton) -> None:
        super().__init__(page)
        self.setObjectName("ToolNavigation")
        self._back = back
        self._page = page
        bar = page.findChild(ToolActionBar)
        output = page.findChild(OutputTargetField)
        if bar is None or output is None:
            raise ValueError("Install the action bar and destination before navigation")
        self._bar = bar
        self._output = output
        self._inputs = page.findChildren(PdfInputPanel)
        self._checks = page.findChildren(SourceCheck)
        self._result: JobResult | None = None
        self._outputs: tuple[Path, ...] = ()
        self._stamps: dict[Path, Stamp] = {}
        self._menu = QMenu(self)
        self._menu.aboutToShow.connect(self._populate_menu)
        self._commands = GhostButton()
        self._commands.setMenu(self._menu)
        self._preview = SecondaryButton()
        self._preview.setObjectName("ToolPreview")
        self._preview.clicked.connect(self._open_preview)
        self._hint = ElidedLabel()
        self._hint.setObjectName("HelpText")
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint.setTextFormat(Qt.TextFormat.PlainText)
        row = QHBoxLayout(self)
        row.setContentsMargins(SPACING["md"], SPACING["xs"], SPACING["md"], SPACING["xs"])
        row.setSpacing(SPACING["sm"])
        row.addWidget(back)
        row.addWidget(self._commands)
        row.addWidget(self._hint, 1)
        row.addWidget(self._preview)
        for sequence, callback in (
            ("Ctrl+O", self._browse),
            ("Ctrl+Shift+S", self._destination),
            ("Ctrl+Shift+P", self._open_preview),
        ):
            key = QShortcut(QKeySequence(sequence), page)
            key.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            key.setAutoRepeat(False)
            key.activated.connect(callback)
        bind_tool_menu(page, self._commands, self._menu)
        self._bar.state_changed.connect(self._refresh)
        for check in self._checks:
            check.changed.connect(self._refresh)
        self._refresh()

    def _browse(self, index: int = 0) -> None:
        if self._bar.is_running() or index >= len(self._inputs):
            return
        target = self._inputs[index]
        if target.isVisibleTo(self._page):
            target.browse()

    def _destination(self) -> None:
        if (
            not self._bar.is_running()
            and self._output._change.isVisibleTo(self._page)
            and self._output._change.isEnabled()
        ):
            self._output.choose_destination()

    def _populate_menu(self) -> None:
        bar = self._bar
        menu = self._menu
        menu.clear()
        locale = bar._locale
        if not bar.is_running():
            for index, panel in enumerate(self._inputs):
                if panel.isVisibleTo(self._page):
                    label = tr("extra.open_input", bar._locale)
                    if len(self._inputs) > 1:
                        label += f" {index + 1}"
                    action = menu.addAction(label + ("" if index else "\tCtrl+O"))
                    action.setEnabled(panel.isEnabled())
                    action.triggered.connect(lambda _checked=False, i=index: self._browse(i))
            if self._output._change.isVisibleTo(self._page):
                change = self._output._change
                destination = menu.addAction(
                    change.toolTip() + "\t" + tr("extra.destination_key", locale)
                )
                destination.setEnabled(change.isEnabled())
                destination.triggered.connect(self._destination)
            preview = menu.addAction(self._preview.text() + "\t" + tr("extra.preview_key", locale))
            preview.setEnabled(self._preview.isEnabled())
            preview.triggered.connect(self._open_preview)
        menu.addSeparator()
        button = bar._cancel if bar.is_running() else bar.action_button()
        if button.isVisibleTo(self._page):
            action = menu.addAction(
                button.text() + ("" if bar.is_running() else "\t" + tr("extra.run_key", locale))
            )
            action.setEnabled(button.isEnabled())
            action.triggered.connect(button.click)
        for control in (bar._open_pdf, bar._open_folder):
            if control.isVisibleTo(self._page):
                menu.addAction(control.text(), control.click)
        menu.addSeparator()
        menu.addAction(tr("button.back", bar._locale) + "\tEsc", self._back.click)

    def _sources(self) -> tuple[Path, ...]:
        outputs = set(self._outputs)
        return tuple(
            path for check in self._checks for path in check.sources() if path not in outputs
        )

    def _refresh(self) -> None:
        bar = self._bar
        locale = bar._locale
        self._commands.setText(tr("extra.tool_actions", locale))
        self._commands.setToolTip(self._commands.text() + " (Alt+M)")
        self._commands.setAccessibleName(self._commands.toolTip())
        self._back.setToolTip(tr("button.back", locale) + " (Esc)")
        if bar._result is not self._result:
            self._result = bar._result
            self._outputs = (
                tuple(
                    path
                    for path in self._result.output_files
                    if path.suffix.lower() in {".pdf", ".jpg", ".png"}
                )
                if self._result and self._result.success
                else ()
            )
            if self._result and self._result.output_stamps:
                self._stamps = dict(
                    zip(self._result.output_files, self._result.output_stamps, strict=True)
                )
            else:
                self._stamps = {p: preview_stamp(p) for p in self._outputs[:1]}
        output = bool(self._outputs)
        source = any(check.sources() for check in self._checks)
        if source and output:
            source = bool(self._sources())
        self._preview.setEnabled(not bar.is_running() and (source or output))
        label = "extra.preview_both" if source and output else "extra.preview"
        self._preview.setText(tr(label, locale))
        self._preview.setAccessibleName(self._preview.text())
        help_key = "extra.preview_help" if source or output else "extra.preview_unavailable"
        self._preview.setToolTip(
            tr(help_key, locale) + " (" + tr("extra.preview_key", locale) + ")"
        )
        self._preview.setAccessibleDescription(self._preview.toolTip())
        hint = ""
        if not bar.is_running():
            if output:
                hint = tr(
                    "extra.preview_ready"
                    if self._outputs[0].suffix.lower() == ".pdf"
                    else "extra.preview_images",
                    locale,
                )
            elif bar.action_button().isEnabled():
                hint = tr("extra.tool_ready", locale)
        self._hint.setText(hint)

    def _open_preview(self) -> None:
        if not self._preview.isEnabled() or self._bar.is_running():
            return
        sources = self._sources()
        if not sources and not self._outputs:
            return

        def stale(path: Path) -> bool:
            return any(check.is_stale(path) for check in self._checks)

        dialog = ToolPreview(
            self,
            self._bar._locale,
            sources,
            self._outputs,
            dict(self._stamps),
            stale,
            self._result.source_pages if self._result else (),
        )
        dialog.open()


def install_page_tool_layout(
    page: QWidget,
    *,
    back: QAbstractButton,
    header: Sequence[QWidget],
    pages: QWidget,
    side_panels: Sequence[QWidget],
) -> QScrollArea:
    """Lay out a page-editing tool (UX contract, rule 1 "page editing" adaptation).

    Back and file actions stay above the scrolling source and settings.
    Below, the source `pages` fill the left; `side_panels` (settings, output,
    action and result) are stacked in that order in a fixed right column. The
    whole content scrolls only when the window is too small for it.
    """

    side = QWidget()
    side.setObjectName("PageToolSideColumn")
    side.setFixedWidth(SIZES["tool_side_column"])
    side_layout = QVBoxLayout(side)
    side_layout.setContentsMargins(0, 0, 0, 0)
    side_layout.setSpacing(SPACING["lg"])
    for panel in side_panels:
        side_layout.addWidget(panel)
    side_layout.addStretch(1)

    body = QHBoxLayout()
    body.setSpacing(SPACING["lg"])
    body.addWidget(pages, 1)
    body.addWidget(side)

    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(SPACING["xxl"], SPACING["xl"], SPACING["xxl"], SPACING["xl"])
    layout.setSpacing(SPACING["md"])
    if isinstance(page, QDialog):
        # A compact row keeps the document and the review controls together.
        layout.setContentsMargins(SPACING["lg"], SPACING["md"], SPACING["lg"], SPACING["md"])
        row = QHBoxLayout()
        row.addWidget(back)
        for widget in header:
            row.addWidget(widget)
        layout.addLayout(row)
    else:
        for widget in header:
            layout.addWidget(widget)
    layout.addLayout(body, 1)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    scroll.setWidget(content)
    root = QVBoxLayout(page)
    root.setContentsMargins(0, 0, 0, 0)
    root.addWidget(scroll)
    if not isinstance(page, QDialog):
        root.insertWidget(0, ToolNavigation(page, back))
    return scroll
