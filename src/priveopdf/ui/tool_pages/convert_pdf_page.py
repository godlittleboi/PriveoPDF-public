"""One conversion form for the qualified PDF export formats."""

from __future__ import annotations

import os
from pathlib import Path
from typing import cast

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.jobs import (
    CONVERSION_FORMATS,
    CONVERSION_TIMEOUT_SECONDS,
    TEXT_FORMATS,
    ConversionFormat,
    ConversionOptions,
    JobRequest,
    JobResult,
    OperationType,
    component_installed,
    conversion_page_limit,
)
from priveopdf.domain.page_ranges import parse_page_ranges, validate_page_numbers
from priveopdf.ui.components import (
    ElidedLabel,
    GhostButton,
    OutputTargetField,
    PdfInputPanel,
    SourceCheck,
    SurfacePanel,
    ToolActionBar,
    job_result_message,
    open_output_folder_if_requested,
    output_suffix,
    proposed_output_directory,
)
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.form_tool_page import FormToolPageMixin
from priveopdf.utils.secure_paths import portable_filename_stem
from priveopdf.workers.job_runner import PageCountResult, QtJobRunner
from priveopdf.workers.process_supervisor import ResourceLimits


class ConvertPdfPage(FormToolPageMixin, QWidget):
    back_requested = Signal()
    workspace_files_added = Signal(list, bool)
    job_completed = Signal(object)
    output_pdf_requested = Signal(object)

    def __init__(self, locale: Locale = "en", settings: AppSettings | None = None) -> None:
        super().__init__()
        self._locale = locale
        self._settings = settings or AppSettings()
        self._input_path: Path | None = None
        self._page_count: int | None = None
        self._source_failure: PageCountResult | None = None
        # SourceCheck does not count again a file it already knows (#485).
        self._known_counts: dict[Path, PageCountResult] = {}
        self._launch_context: ToolLaunchContext | None = None
        self._result: JobResult | None = None
        self._job_pages: tuple[int, ...] = ()
        self._job_runner = QtJobRunner(
            self,
            timeout_seconds=CONVERSION_TIMEOUT_SECONDS,
            limits=ResourceLimits(cpu_seconds=CONVERSION_TIMEOUT_SECONDS),
        )
        self._job_runner.finished.connect(self._operation_finished)
        self._job_runner.progress.connect(self._progress)
        self._description = QLabel()
        self._description.setObjectName("HelpText")
        self._description.setWordWrap(True)
        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._input = PdfInputPanel(multiple=False, locale=locale)
        self._input.paths_selected.connect(self._handle_files)
        self._document = ElidedLabel()
        self._source_check = SourceCheck(locale, page_plan=True)
        self._source_check.changed.connect(self._update_state)
        self._source_check.checked.connect(self._source_counted)
        self._format_label = QLabel()
        self._format = QComboBox()
        self._format.setObjectName("ConversionFormat")
        for output_format in CONVERSION_FORMATS:
            if output_format != "pdfa" or component_installed("pdfa"):
                self._format.addItem("", output_format)
        self._format_label.setBuddy(self._format)
        self._format.currentIndexChanged.connect(self._format_changed)
        self._pages_label = QLabel()
        self._pages_input = QLineEdit()
        self._pages_input.setObjectName("ConversionPages")
        self._pages_input.setMaxLength(2000)
        self._pages_label.setBuddy(self._pages_input)
        self._pages_input.textChanged.connect(self._settings_changed)
        self._dpi_label = QLabel()
        self._dpi = QComboBox()
        self._dpi.setObjectName("ConversionResolution")
        for dpi in (72, 150, 300):
            self._dpi.addItem("", dpi)
        self._dpi.setCurrentIndex(1)
        self._dpi_label.setBuddy(self._dpi)
        self._dpi.currentIndexChanged.connect(self._settings_changed)
        self._keep_text = QCheckBox()
        self._keep_text.toggled.connect(self._settings_changed)
        self._help = QLabel()
        self._help.setObjectName("HelpText")
        self._help.setWordWrap(True)
        self._output = OutputTargetField(
            "directory",
            locale,
            extension=".txt",
            neutral_names=self._settings.neutral_output_names(),
        )
        self._output.changed.connect(self._settings_changed)
        self._action_bar = ToolActionBar(locale)
        self._action_bar.set_action_text_key("convert.action")
        self._action_bar.open_pdf_requested.connect(self.output_pdf_requested.emit)
        self._action_bar.returned.connect(self._update_state)
        self._action_bar.action_requested.connect(self._start)
        self._action_bar.cancel_requested.connect(self._job_runner.cancel)
        panel = SurfacePanel(role="primary")
        controls = QVBoxLayout(panel)
        controls.setContentsMargins(*(SPACING["lg"],) * 4)
        controls.setSpacing(SPACING["md"])
        fields = QFormLayout()
        fields.setSpacing(SPACING["sm"])
        fields.addRow(self._format_label, self._format)
        fields.addRow(self._pages_label, self._pages_input)
        fields.addRow(self._dpi_label, self._dpi)
        fields.addRow(self._keep_text)
        controls.addLayout(fields)
        for widget in (self._help, self._output, self._action_bar):
            controls.addWidget(widget)
        self._install_form_layout(panel)
        self.set_locale(locale)

    def _set_input(self, path: Path) -> None:
        if self._job_runner.is_running():
            return
        if path != self._input_path:
            self._input_path = path
            self._restore_count(self._known_counts.get(path))
            self._keep_text.setChecked(False)
            self._pages_input.clear()
            self._document.setText(path.name)
            self._input.set_loaded(True)
            self._output.clear()
            self._propose_output()
            self._settings_changed()
        elif self._source_check.is_stale(path):
            self._pages_input.clear()  # Typed for the previous version of the file.
        self._source_check.check([path])

    def _source_counted(self, result: object) -> None:
        if not isinstance(result, PageCountResult):
            return
        self._known_counts[result.pdf_path] = result
        if result.pdf_path == self._input_path:
            self._restore_count(result)
            self._update_state()

    def _restore_count(self, result: PageCountResult | None) -> None:
        self._page_count = result.page_count if result is not None and result.success else None
        self._source_failure = result if result is not None and not result.success else None

    def output_format(self) -> ConversionFormat:
        return cast(ConversionFormat, self._format.currentData())

    def page_numbers(self) -> tuple[int, ...]:
        if self._page_count is None or not 1 <= self._page_count <= conversion_page_limit(
            self.output_format()
        ):
            raise ValueError("source page count outside conversion limits")
        text = self._pages_input.text().strip()
        pages = (
            tuple(sorted(set(parse_page_ranges(text))))
            if text
            else tuple(range(1, self._page_count + 1))
        )
        validate_page_numbers(pages, self._page_count)
        return pages

    def _format_changed(self, *_args: object) -> None:
        fmt = self.output_format()
        self._keep_text.setChecked(False)
        if fmt in {"jpg", "png"}:
            self._output.set_mode("directory", extension=".txt")
        else:
            self._output.set_mode("file", extension=".pdf" if fmt == "pdfa" else f".{fmt}")
        self._propose_output()
        self._settings_changed()

    def _propose_output(self) -> None:
        if self._input_path is not None:
            directory = proposed_output_directory(self._input_path, self._settings)
            self._output.propose(
                directory,
                self._input_path.stem,
                output_suffix(
                    "archive"
                    if self.output_format() == "pdfa"
                    else "slides"
                    if self.output_format() in {"odp", "pptx"}
                    else "convert_pdf",
                    self._locale,
                ),
            )

    def _settings_changed(self, *_args: object) -> None:
        self._result = None
        self._action_bar.clear_result()
        self._update_state()

    def _build_job(self) -> JobRequest:
        destination = self._output.path()
        if self._input_path is None or destination is None:
            raise ValueError("conversion source or destination missing")
        single_file = self.output_format() not in {"jpg", "png"}
        return JobRequest(
            OperationType.CONVERT_PDF,
            (self._input_path,),
            destination.parent if single_file else destination,
            ConversionOptions(
                output_format=self.output_format(),
                page_numbers=self.page_numbers(),
                dpi=cast(int, self._dpi.currentData()),
                output_path=destination if single_file else None,
                keep_text=self._keep_text.isChecked(),
                base_name=self._output.neutral_stem()
                or portable_filename_stem(self._input_path.stem),
            ),
        )

    def _start(self) -> None:
        if self._job_runner.is_running() or self._blocker():
            self._update_state()
            return
        job = self._build_job()
        self._job_pages = self.page_numbers()
        self._result = None
        self._job_runner.start(job)
        self._action_bar.set_running(tr("convert.progress", self._locale))
        self._update_state()

    def _progress(self, done: int, total: int) -> None:
        self._action_bar.set_progress(done, total, tr("convert.progress", self._locale))

    def _operation_finished(self, result: JobResult) -> None:
        if result.success:
            self._output.refresh()
        self._result = result
        self._action_bar.finish(
            result,
            tr("convert.validated", self._locale)
            if result.success and self.output_format() == "pdfa"
            else job_result_message(result, self._locale, "convert"),
            page_count=len(self._job_pages) or None,
        )
        if result.success:
            open_output_folder_if_requested(self._settings, result)
        self._update_state()
        self.job_completed.emit(result)

    def _blocker(self) -> str:
        if self._input_path is None:
            return tr("tool.required.source", self._locale)
        problem = self._source_check.blocker_text()
        if problem:
            return problem
        if self._source_failure is not None:
            return job_result_message(
                JobResult(
                    False, (), (), "Source check failed", self._source_failure.technical_detail
                ),
                self._locale,
                "convert",
            )
        if self._page_count is None:
            return tr("source.checking", self._locale)
        if self._page_count > conversion_page_limit(self.output_format()):
            return tr("convert.error.conversion_limit", self._locale)
        try:
            pages = self.page_numbers()
        except ValueError:
            return tr("convert.required.pages", self._locale, count=self._page_count)
        destination = self._output.path()
        if destination is None:
            return tr("tool.required.output", self._locale)
        if self.output_format() not in {"jpg", "png"}:
            targets = (destination,)
        else:
            stem = self._output.neutral_stem() or portable_filename_stem(self._input_path.stem)
            targets = tuple(destination / f"{stem}_page-{n}.{self.output_format()}" for n in pages)
        if any(os.path.lexists(target) for target in targets):  # Never raises, unlike Path.
            return tr("convert.required.output_exists", self._locale)
        return ""

    def _update_state(self, *_args: object) -> None:
        busy = self._job_runner.is_running()
        for widget in (self._input, self._format, self._pages_input, self._dpi, self._output):
            widget.setEnabled(not busy)
        fmt = self.output_format()
        self._keep_text.setVisible(fmt in {"pptx", "pdfa"})
        self._keep_text.setEnabled(not busy)
        if fmt in {"pptx", "pdfa"}:
            self._keep_text.setText(tr(f"convert.keep.{fmt}", self._locale))
        text_output = fmt in TEXT_FORMATS or (fmt == "pptx" and self._keep_text.isChecked())
        help_format = fmt + "_text" if self._keep_text.isChecked() else fmt
        self._dpi_label.setVisible(not text_output)
        self._dpi.setVisible(not text_output)
        self._help.setText(
            tr(
                (
                    "convert.help.images.neutral"
                    if self._output.neutral_stem()
                    else "convert.help.images"
                )
                if fmt in {"jpg", "png"}
                else "convert.help.text"
                if fmt == "txt"
                else f"convert.help.{help_format}",
                self._locale,
            )
        )
        self._action_bar.set_blocker(self._blocker())

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        for widget, key in (
            (self._description, "tool.convert_pdf.description"),
            (self._back, "button.back"),
            (self._format_label, "convert.format"),
            (self._pages_label, "convert.pages"),
            (self._dpi_label, "convert.resolution"),
        ):
            widget.setText(tr(key, locale))
        for index in range(self._format.count()):
            self._format.setItemText(
                index, tr(f"convert.format.{self._format.itemData(index)}", locale)
            )
        for index in range(self._dpi.count()):
            self._dpi.setItemText(index, tr("convert.dpi", locale, dpi=self._dpi.itemData(index)))
        self._format.setAccessibleName(tr("convert.format", locale))
        self._pages_input.setAccessibleName(tr("convert.pages", locale))
        self._pages_input.setPlaceholderText(tr("convert.pages.placeholder", locale))
        self._dpi.setAccessibleName(tr("convert.resolution", locale))
        self._input.set_locale(locale)
        self._source_check.set_locale(locale)
        self._output.set_locale(locale)
        self._action_bar.set_locale(locale)
        self._propose_output()
        if self._result is not None:
            self._action_bar.finish(
                self._result, job_result_message(self._result, locale, "convert")
            )
        self._update_state()
