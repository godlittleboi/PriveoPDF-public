"""Create a PDF from ordered images or a text file, outside the PDF session."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.jobs import (
    CREATE_DOCUMENT_SUFFIXES,
    CREATE_MAX_IMAGES,
    CREATE_ORIENTATIONS,
    CREATE_PAPER_SIZES,
    CREATE_SHEET_SUFFIXES,
    CREATE_SLIDE_SUFFIXES,
    CreatePdfOptions,
    JobRequest,
    JobResult,
    OperationType,
    create_pdf_sources_valid,
)
from priveopdf.ui.components import (
    GhostButton,
    OutputTargetField,
    PdfInputPanel,
    SecondaryButton,
    SurfacePanel,
    ToolActionBar,
    install_page_tool_layout,
    job_result_message,
    open_output_folder_if_requested,
    output_suffix,
    proposed_output_directory,
)
from priveopdf.ui.components.pdf_input import open_dialog_directory
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.workers.job_runner import QtJobRunner


class _CreationInput(PdfInputPanel):
    """Reuse the common source controls. The window handles non-PDF drops."""

    def __init__(self, locale: Locale, settings: AppSettings, *, html_only: bool = False) -> None:
        self._html_only = html_only
        super().__init__(multiple=True, locale=locale, settings=settings)
        self._dropzone.setAcceptDrops(False)
        self._dropzone._subtitle_label.setWordWrap(True)

    def set_locale(self, locale: Locale) -> None:
        super().set_locale(locale)
        self._dropzone.set_text(
            tr("html.drop" if self._html_only else "create.drop", locale),
            tr("html.formats" if self._html_only else "create.formats", locale),
        )
        self._compact_button.setText(tr("create.add", locale))

    def _browse_directly(self) -> None:
        settings = self._settings or AppSettings()
        if self._html_only:
            file, _ = QFileDialog.getOpenFileName(
                self,
                tr("html.drop", self._locale),
                open_dialog_directory(settings),
                tr("html.filter", self._locale),
            )
            if file:
                settings.set_last_open_dir(Path(file).parent)
                self.accept_paths([Path(file)])
            return
        files, _ = QFileDialog.getOpenFileNames(
            self,
            tr("create.choose", self._locale),
            open_dialog_directory(settings),
            tr("create.filter", self._locale),
        )
        if files:
            settings.set_last_open_dir(Path(files[0]).parent)
            self.accept_paths([Path(name) for name in files])

    def accept_paths(self, paths: list[Path]) -> None:
        if paths and self.isEnabled():
            self.paths_selected.emit(paths)


class CreatePdfPage(QWidget):
    back_requested = Signal()
    job_completed = Signal(object)
    output_pdf_requested = Signal(object)

    def __init__(
        self, locale: Locale = "en", settings: AppSettings | None = None, *, html_only: bool = False
    ) -> None:
        self._html_only = html_only
        super().__init__()
        self._settings = settings or AppSettings()
        self._locale = locale
        self._result: JobResult | None = None
        self._first: Path | None = None
        self._job_runner = QtJobRunner(self)
        self._job_runner.finished.connect(self._finished)
        self._job_runner.progress.connect(self._progress)
        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._description = QLabel()
        self._description.setObjectName("HelpText")
        self._description.setWordWrap(True)
        self._input = _CreationInput(locale, self._settings, html_only=html_only)
        self._input.paths_selected.connect(self.add_files)
        self._files = QListWidget()
        self._files.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._files.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._files.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self._files.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._files.model().rowsMoved.connect(self._sources_changed)
        self._files.currentRowChanged.connect(self._update_state)
        self._up = SecondaryButton()
        self._up.clicked.connect(lambda: self._move(-1))
        self._down = SecondaryButton()
        self._down.clicked.connect(lambda: self._move(1))
        self._remove = SecondaryButton()
        self._remove.clicked.connect(self._remove_current)
        self._clear = GhostButton()
        self._clear.clicked.connect(self._clear_files)

        self._sources = QWidget()
        left = QVBoxLayout(self._sources)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(SPACING["md"])
        left.addWidget(self._input)
        left.addWidget(self._files, 1)
        controls = QHBoxLayout()
        controls.setSpacing(SPACING["sm"])
        for button in (self._up, self._down, self._remove, self._clear):
            controls.addWidget(button)
        left.addLayout(controls)

        self._panel = SurfacePanel(role="primary")
        form = QFormLayout(self._panel)
        form.setContentsMargins(*(SPACING["md"],) * 4)
        form.setSpacing(SPACING["sm"])
        self._size = QComboBox()
        self._size.addItems(CREATE_PAPER_SIZES)
        self._orientation = QComboBox()
        for value in CREATE_ORIENTATIONS:
            self._orientation.addItem("", value)
        self._margin = QSpinBox()
        self._margin.setRange(0, 50)
        self._margin.setValue(10)
        self._labels = []
        for widget, key in (
            (self._size, "blank.label.format"),
            (self._orientation, "blank.label.orientation"),
            (self._margin, "create.margin"),
        ):
            label = QLabel()
            label.setBuddy(widget)
            self._labels.append((label, widget, key))
            form.addRow(label, widget)

        self._output = OutputTargetField(
            "file", locale, neutral_names=self._settings.neutral_output_names()
        )
        self._action_bar = ToolActionBar(locale)
        self._action_bar.set_action_text_key("create.action")
        self._action_bar.returned.connect(self._update_state)
        self._action_bar.action_requested.connect(self._start)
        self._action_bar.cancel_requested.connect(self._job_runner.cancel)
        self._action_bar.open_pdf_requested.connect(self.output_pdf_requested.emit)
        self._output.changed.connect(self._changed)
        self._size.currentIndexChanged.connect(self._changed)
        self._orientation.currentIndexChanged.connect(self._changed)
        self._margin.valueChanged.connect(self._changed)
        install_page_tool_layout(
            self,
            back=self._back,
            header=(self._description,),
            pages=self._sources,
            side_panels=(self._panel, self._output, self._action_bar),
        )
        self.set_locale(locale)

    def set_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        if context and context.active_document is None and context.input_files:
            self.add_files(list(context.input_files))

    def busy_document_paths(self) -> tuple[Path, ...]:
        return self._paths() if self._job_runner.is_running() else ()

    def _paths(self) -> tuple[Path, ...]:
        return tuple(
            Path(self._files.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self._files.count())
        )

    def add_files(self, paths: list[Path]) -> None:
        if not paths or self._job_runner.is_running():
            return
        if self._html_only and (
            len(paths) != 1 or paths[0].suffix.lower() not in {".htm", ".html"} or self._paths()
        ):
            self._action_bar.show_error(tr("html.formats", self._locale))
            return
        if not create_pdf_sources_valid((*self._paths(), *paths)):
            self._result = None
            self._action_bar.show_error(tr("create.invalid", self._locale, count=CREATE_MAX_IMAGES))
            return
        for path in paths:
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self._files.addItem(item)
        self._files.setCurrentRow(self._files.count() - 1)
        self._sources_changed()

    def _move(self, offset: int) -> None:
        index = self._files.currentRow()
        if 0 <= index < self._files.count() and 0 <= index + offset < self._files.count():
            self._files.insertItem(index + offset, self._files.takeItem(index))
            self._files.setCurrentRow(index + offset)
            self._sources_changed()

    def _remove_current(self) -> None:
        self._files.takeItem(self._files.currentRow())
        self._sources_changed()

    def _clear_files(self) -> None:
        self._files.clear()
        self._sources_changed()

    def _sources_changed(self, *_args: object) -> None:
        first = next(iter(self._paths()), None)
        if first != self._first:
            self._first = first
            if first is None:
                self._output.clear()
            else:
                self._propose()
        self._changed()

    def _propose(self) -> None:
        if self._first is not None:
            self._output.propose(
                proposed_output_directory(self._first, self._settings),
                self._first.stem,
                output_suffix("create_pdf", self._locale),
            )

    def _changed(self, *_args: object) -> None:
        self._result = None
        self._action_bar.clear_result()
        self._update_state()

    def _blocker(self) -> str:
        if self._first is None:
            return tr("html.formats" if self._html_only else "create.formats", self._locale)
        output = self._output.path()
        if output is None:
            return tr("tool.required.output", self._locale)
        if os.path.lexists(output):
            return tr("convert.required.output_exists", self._locale)
        return ""

    def _update_state(self, *_args: object) -> None:
        count = self._files.count()
        current = self._files.currentRow()
        document = (
            self._first is not None and self._first.suffix.lower() in CREATE_DOCUMENT_SUFFIXES
        )
        self._input.set_loaded(bool(count))
        self._input.setVisible(not document)
        self._files.setVisible(bool(count))
        self._clear.setVisible(count > 1)
        self._remove.setVisible(bool(count))
        self._remove.setEnabled(current >= 0)
        self._up.setVisible(count > 1)
        self._down.setVisible(count > 1)
        self._up.setEnabled(current > 0)
        self._down.setEnabled(0 <= current < count - 1)
        description = (
            "tool.html_to_pdf.description" if self._html_only else "tool.create_pdf.description"
        )
        if document and self._first is not None:
            suffix = self._first.suffix.lower()
            if suffix in CREATE_SHEET_SUFFIXES:
                description = "create.sheet"
            elif suffix in CREATE_SLIDE_SUFFIXES:
                description = "create.slides"
            elif suffix in {".docx", ".odt"}:
                description = "create.word"
            else:
                description = "create.text" if suffix == ".txt" else "create.document"
        self._description.setText(tr(description, self._locale))
        enabled = not self._job_runner.is_running()
        for widget in (self._sources, self._panel, self._output):
            widget.setEnabled(enabled)
        self._action_bar.set_blocker(self._blocker())

    def _build_job(self) -> JobRequest:
        output = self._output.path()
        if output is None:
            raise ValueError("missing output")
        return JobRequest(
            OperationType.CREATE_PDF,
            self._paths(),
            output.parent,
            CreatePdfOptions(
                output_path=output,
                paper_size=self._size.currentText(),
                orientation=self._orientation.currentData(),
                margin_mm=self._margin.value(),
            ),
        )

    def _start(self) -> None:
        if self._job_runner.is_running() or self._blocker():
            self._update_state()
            return
        job = self._build_job()
        self._result = None
        self._job_runner.start(job)
        self._action_bar.set_running(
            tr("create.progress", self._locale),
            expected_pages=None
            if job.input_files[0].suffix.lower() in CREATE_DOCUMENT_SUFFIXES
            else len(job.input_files),
        )
        self._update_state()

    def _progress(self, done: int, total: int) -> None:
        self._action_bar.set_progress(done, total, tr("create.progress", self._locale))

    def _finished(self, result: JobResult) -> None:
        if result.success:
            self._output.refresh()
            open_output_folder_if_requested(self._settings, result)
        self._result = result
        self.job_completed.emit(result)
        self._action_bar.finish(result, job_result_message(result, self._locale, "create"))
        self._update_state()

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        for button, key in (
            (self._back, "button.back"),
            (self._up, "button.up"),
            (self._down, "button.down"),
            (self._remove, "button.remove"),
            (self._clear, "create.clear"),
        ):
            button.setText(tr(key, locale))
        self._files.setAccessibleName(tr("create.order", locale))
        self._margin.setSuffix(tr("create.mm", locale))
        for label, widget, key in self._labels:
            label.setText(tr(key, locale))
            widget.setAccessibleName(label.text())
        for index, key in enumerate(
            ("create.auto", "blank.orientation.portrait", "blank.orientation.landscape")
        ):
            self._orientation.setItemText(index, tr(key, locale))
        for component in (self._input, self._output, self._action_bar):
            component.set_locale(locale)
        self._propose()
        if self._result is not None:
            self._action_bar.finish(
                self._result, job_result_message(self._result, locale, "create")
            )
        self._update_state()
