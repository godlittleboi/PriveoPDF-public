from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.jobs import (
    IMAGE_RESOLUTIONS,
    JPEG_QUALITY_DEFAULT,
    JPEG_QUALITY_MAX,
    JPEG_QUALITY_MIN,
    CompressionOptions,
    JobRequest,
    JobResult,
    OperationType,
)
from priveopdf.domain.presets import MAX_COMPRESSION_PRESETS, valid_name
from priveopdf.ui.components import (
    ElidedLabel,
    GhostButton,
    OutputTargetField,
    PdfInputPanel,
    SecondaryButton,
    SourceCheck,
    SurfacePanel,
    ToolActionBar,
    job_result_message,
    open_output_folder_if_requested,
    output_suffix,
    proposed_output_directory,
)
from priveopdf.ui.components.tool_flow import format_bytes, format_decimal
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.form_tool_page import FormToolPageMixin
from priveopdf.workers.job_runner import QtJobRunner

_PRESETS = {"screen": (65, 96), "share": (78, 150), "print": (92, 300)}


class CompressPdfPage(FormToolPageMixin, QWidget):
    back_requested = Signal()
    workspace_files_added = Signal(list, bool)
    job_completed = Signal(object)
    output_pdf_requested = Signal(object)

    def __init__(self, locale: Locale = "en", settings: AppSettings | None = None) -> None:
        super().__init__()
        self._locale = locale
        self._settings = settings or AppSettings()
        self._input_path: Path | None = None
        self._launch_context: ToolLaunchContext | None = None
        self._result: JobResult | None = None
        self._job_runner = QtJobRunner(self)
        self._job_runner.finished.connect(self._operation_finished)
        self._description = QLabel()
        self._description.setObjectName("HelpText")
        self._description.setWordWrap(True)
        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._input = PdfInputPanel(multiple=False, locale=locale)
        self._input.paths_selected.connect(self._handle_files)
        self._document = ElidedLabel()
        # L4: the source is checked on load; a problem is shown under it.
        self._source_check = SourceCheck(locale)
        self._source_check.changed.connect(self._update_state)
        self._lossless = QRadioButton()
        self._strong = QRadioButton()
        self._repair = QRadioButton()
        self._recover = QCheckBox()
        self._recover.toggled.connect(self._settings_changed)
        self._repair.toggled.connect(self._repair_changed)
        self._lossless.setChecked(True)
        self._warning = QLabel()
        self._warning.setObjectName("HelpText")
        self._warning.setWordWrap(True)
        self._strong.toggled.connect(self._settings_changed)
        self._preset_label = QLabel()
        self._preset = QComboBox()
        self._preset_label.setBuddy(self._preset)
        for key in ("custom", *_PRESETS):
            self._preset.addItem("", key)
        self._presets = self._settings.compression_presets()
        self._preset.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._preset.setMinimumContentsLength(15)
        self._save = SecondaryButton()
        self._save.clicked.connect(self._save_preset)
        self._forget = SecondaryButton()
        self._forget.clicked.connect(self._remove_preset)
        self._list_presets()
        self._preset.currentIndexChanged.connect(self._apply_preset)
        self._dpi_label = QLabel()
        self._dpi = QComboBox()
        self._dpi_label.setBuddy(self._dpi)
        self._dpi.addItem("", None)
        for dpi in IMAGE_RESOLUTIONS:
            self._dpi.addItem("", dpi)
        self._dpi.currentIndexChanged.connect(self._customize)
        self._quality_label = QLabel()
        self._quality = QSpinBox()
        self._quality.setRange(JPEG_QUALITY_MIN, JPEG_QUALITY_MAX)
        self._quality.setValue(JPEG_QUALITY_DEFAULT)
        self._quality.setButtonSymbols(QSpinBox.ButtonSymbols.PlusMinus)
        self._quality_label.setBuddy(self._quality)
        self._quality.valueChanged.connect(self._customize)
        self._large_only = QCheckBox()
        self._large_only.toggled.connect(self._customize)
        self._web = QCheckBox()
        self._web.toggled.connect(self._settings_changed)
        self._output = OutputTargetField(
            "file", locale, neutral_names=self._settings.neutral_output_names()
        )
        self._output.changed.connect(self._settings_changed)
        self._action_bar = ToolActionBar(locale)
        self._action_bar.set_action_text_key("compress.action")
        self._action_bar.action_requested.connect(self._start)
        self._action_bar.cancel_requested.connect(self._job_runner.cancel)
        self._action_bar.open_pdf_requested.connect(self.output_pdf_requested.emit)
        panel = SurfacePanel(role="primary")
        controls = QVBoxLayout(panel)
        controls.setContentsMargins(*(SPACING["sm"],) * 4)
        controls.setSpacing(SPACING["sm"])
        for row in (
            (self._lossless, self._strong, self._repair),
            (self._preset_label, self._preset, self._save, self._forget),
            (self._dpi_label, self._dpi, self._quality_label, self._quality),
        ):
            choices = QHBoxLayout()
            choices.setSpacing(SPACING["md"])
            for choice in row:
                choices.addWidget(choice)
            choices.addStretch(1)
            controls.addLayout(choices)
        for widget in (
            self._large_only,
            self._recover,
            self._warning,
            self._web,
            self._output,
            self._action_bar,
        ):
            controls.addWidget(widget)
        self._install_form_layout(panel)
        self.set_locale(locale)

    def _set_input(self, path: Path) -> None:
        if self._job_runner.is_running():
            return
        if path == self._input_path:
            # L4: the same file may have changed (unlocked in place): check it again.
            self._source_check.check([path])
            return
        # A larger copy is a per-document choice.
        if self._input_path is not None:
            self._web.setChecked(False)
            if self._repair.isChecked():
                self._lossless.setChecked(True)
        self._input_path = path
        self._result = None
        self._document.setText(path.name)
        self._input.set_loaded(True)
        self._output.clear()
        self._propose_output()
        self._action_bar.clear_result()
        self._source_check.check([path])
        self._update_state()

    def _propose_output(self) -> None:
        source = self._input_path
        if source is not None:
            directory = proposed_output_directory(source, self._settings)
            suffix = "repair" if self._repair.isChecked() else "compress"
            self._output.propose(directory, source.stem, output_suffix(suffix, self._locale))

    def _repair_changed(self, enabled: bool) -> None:
        self._recover.setChecked(False)
        if enabled:
            self._web.setChecked(False)
        self._action_bar.set_action_text_key("repair.action" if enabled else "compress.action")
        self._propose_output()
        self._settings_changed()

    def _list_presets(self, selected: str = "") -> None:
        with QSignalBlocker(self._preset):
            while self._preset.count() > 1 + len(_PRESETS):
                self._preset.removeItem(self._preset.count() - 1)
            for name in self._presets:
                self._preset.addItem("★ " + name, "user:" + name)
            self._preset.setCurrentIndex(max(0, self._preset.findData("user:" + selected)))
        self._preset.setToolTip(selected)

    def _save_preset(self) -> None:
        name, ok = QInputDialog.getText(
            self, tr("compress.save", self._locale), tr("compress.name", self._locale)
        )
        if not ok:
            return
        name = name.strip()
        if not valid_name(name) or len(name) > 32:
            self._action_bar.show_error(tr("compress.name_error", self._locale))
            return
        items = self._settings.compression_presets()
        existing = next((key for key in items if key.casefold() == name.casefold()), None)
        if existing:
            if not self._confirm("compress.update", existing):
                return
            name = existing
        elif len(items) >= MAX_COMPRESSION_PRESETS:
            self._action_bar.show_error(tr("compress.limit", self._locale))
            return
        items[name] = self._quality.value(), self._dpi.currentData(), self._large_only.isChecked()
        if not self._settings.set_compression_presets(items):
            self._action_bar.show_error(tr("compress.store_error", self._locale))
            return
        self._presets = items
        self._list_presets(name)
        self._settings_changed()

    def _confirm(self, key: str, name: str) -> bool:
        buttons = QMessageBox.StandardButton
        return (
            QMessageBox.question(
                self,
                tr("compress.preset", self._locale),
                tr(key, self._locale, name=name),
                buttons.Yes | buttons.No,
                buttons.No,
            )
            == buttons.Yes
        )

    def _remove_preset(self) -> None:
        name = self._preset.currentData().removeprefix("user:")
        if name not in self._presets or not self._confirm("compress.forget", name):
            return
        items = self._settings.compression_presets()
        items.pop(name, None)
        if not self._settings.set_compression_presets(items):
            self._action_bar.show_error(tr("compress.store_error", self._locale))
            return
        self._presets = items
        self._list_presets()
        self._settings_changed()

    def _apply_preset(self) -> None:
        key = self._preset.currentData()
        self._preset.setToolTip(self._preset.currentText())
        with (
            QSignalBlocker(self._quality),
            QSignalBlocker(self._dpi),
            QSignalBlocker(self._large_only),
        ):
            if key.startswith("user:"):
                quality, dpi, large = self._presets[key.removeprefix("user:")]
                self._large_only.setChecked(large)
            elif key in _PRESETS:
                quality, dpi = _PRESETS[key]
            else:
                self._settings_changed()
                return
            self._quality.setValue(quality)
            self._dpi.setCurrentIndex(self._dpi.findData(dpi))
        self._settings_changed()

    def _customize(self) -> None:
        with QSignalBlocker(self._preset):
            self._preset.setCurrentIndex(0)
            self._preset.setToolTip("")
        self._settings_changed()

    def _settings_changed(self, *_args: object) -> None:
        self._result = None
        self._action_bar.clear_result()
        self._update_state()

    def _build_job(self) -> JobRequest:
        output_path = self._output.path()
        if self._input_path is None or output_path is None:
            raise ValueError("compression input or destination missing")
        strong = self._strong.isChecked()
        repair = "recover" if self._recover.isChecked() else "repair"
        return JobRequest(
            OperationType.COMPRESS_PDF,
            (self._input_path,),
            output_path.parent,
            CompressionOptions(
                output_path,
                repair if self._repair.isChecked() else ("strong" if strong else "lossless"),
                jpeg_quality=self._quality.value() if strong else JPEG_QUALITY_DEFAULT,
                large_images_only=strong and self._large_only.isChecked(),
                linearize=self._web.isChecked(),
                dpi=self._dpi.currentData() if strong else None,
            ),
        )

    def _start(self) -> None:
        if self._job_runner.is_running() or self._blocker():
            return
        self._result = None
        self._job_runner.start(self._build_job())
        progress = "repair.progress" if self._repair.isChecked() else "compress.progress"
        self._action_bar.set_running(tr(progress, self._locale))
        self._update_state()

    def _operation_finished(self, result: JobResult) -> None:
        if result.success:
            # Next free name first: a destination change clears the displayed result.
            self._output.refresh()
        self._result = result
        self._action_bar.finish(result, self._result_message(result), show_size=False)
        if result.success:
            open_output_folder_if_requested(self._settings, result)
        self._update_state()
        # Keep the measurement visible even when launched from a PDF (contract adaptation).
        self.job_completed.emit(result)

    def _result_message(self, result: JobResult) -> str:
        if result.technical_detail == "compression_no_gain":
            return tr("compress.no_gain", self._locale)
        tool = "repair" if self._repair.isChecked() else "compress"
        message = job_result_message(result, self._locale, tool)
        sizes = result.compression
        if result.success and sizes is not None:
            change = format_decimal(-sizes.reduction_percent or 0.0, self._locale)
            key = "compress.web_result" if sizes.linearized else "compress.result"
            message += "\n" + tr(
                ("repair.recovered" if self._recover.isChecked() else "repair.result")
                if sizes.repaired
                else key,
                self._locale,
                before=format_bytes(sizes.source_bytes, self._locale),
                after=format_bytes(sizes.candidate_bytes, self._locale),
                gain=format_decimal(sizes.reduction_percent, self._locale),
                change=("+" if sizes.candidate_bytes > sizes.source_bytes else "") + change,
                duration=format_decimal(result.duration_ms / 1000, self._locale, 2),
            )
        return message

    def _blocker(self) -> str:
        if self._input_path is None:
            return tr("tool.required.source", self._locale)
        problem = self._source_check.blocker_text()
        # Only explicit repair may try a PDF the page counter could not open.
        if problem and not (
            self._repair.isChecked()
            and self._source_check.problem() == "invalid"
            and not self._source_check.is_checking()
        ):
            return problem
        if self._output.path() is None:
            return tr("tool.required.output", self._locale)
        return ""

    def _update_state(self, *_args: object) -> None:
        busy = self._job_runner.is_running()
        for widget in (
            self._input,
            self._lossless,
            self._strong,
            self._repair,
            self._recover,
            self._save,
            self._preset,
            self._dpi,
            self._quality,
            self._large_only,
            self._web,
            self._output,
        ):
            widget.setEnabled(not busy)
        repair = self._repair.isChecked()
        self._forget.setEnabled(not busy and self._preset.currentIndex() > len(_PRESETS))
        self._recover.setVisible(repair)
        self._web.setVisible(not repair)
        warning = "repair.recover_warning" if self._recover.isChecked() else "repair.warning"
        self._warning.setText(tr(warning if repair else "compress.warning", self._locale))
        self._warning.setVisible(repair or self._strong.isChecked())
        for widget in (
            self._preset_label,
            self._save,
            self._forget,
            self._preset,
            self._dpi_label,
            self._dpi,
            self._quality_label,
            self._quality,
            self._large_only,
        ):
            widget.setVisible(self._strong.isChecked())
        self._action_bar.set_blocker(self._blocker())

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        for widget, key in (
            (self._description, "tool.compress.description"),
            (self._back, "button.back"),
            (self._lossless, "compress.lossless"),
            (self._strong, "compress.strong"),
            (self._preset_label, "compress.preset"),
            (self._dpi_label, "compress.resolution"),
            (self._quality_label, "compress.quality"),
            (self._large_only, "compress.large_only"),
            (self._web, "compress.web"),
            (self._repair, "compress.repair"),
            (self._recover, "repair.recover"),
            (self._save, "compress.save"),
            (self._forget, "compress.delete"),
        ):
            widget.setText(tr(key, locale))
        self._quality.setAccessibleName(self._quality_label.text())
        self._preset.setAccessibleName(self._preset_label.text())
        self._dpi.setAccessibleName(self._dpi_label.text())
        for index in range(1 + len(_PRESETS)):
            key = self._preset.itemData(index)
            self._preset.setItemText(index, tr(f"compress.preset.{key}", locale))
        self._preset.setToolTip(self._preset.currentText())
        self._dpi.setItemText(0, tr("compress.original", locale))
        for index, dpi in enumerate(IMAGE_RESOLUTIONS, 1):
            self._dpi.setItemText(index, tr("convert.dpi", locale, dpi=dpi))
        self._input.set_locale(locale)
        self._source_check.set_locale(locale)
        self._output.set_locale(locale)
        self._action_bar.set_locale(locale)
        # Updating the suggested suffix can emit changed. Keep the last result.
        result = self._result
        self._propose_output()
        self._result = result
        if self._result is not None:
            self._action_bar.finish(
                self._result, self._result_message(self._result), show_size=False
            )
        self._update_state()
