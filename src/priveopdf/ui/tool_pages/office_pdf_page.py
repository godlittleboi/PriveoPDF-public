"""Convert one local office document with its original print layout."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.jobs import JobResult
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
from priveopdf.workers.office_conversion import (
    OFFICE_SUFFIXES,
    OfficeKind,
    OfficeRequest,
    SheetInventory,
)
from priveopdf.workers.office_runner import OfficeRunner


class _OfficeInput(PdfInputPanel):
    def __init__(self, kind: OfficeKind, locale: Locale, settings: AppSettings) -> None:
        self._suffixes = OFFICE_SUFFIXES[kind]
        super().__init__(multiple=False, locale=locale, settings=settings)
        self._dropzone.setAcceptDrops(False)
        self._dropzone._title_label.setWordWrap(True)

    def title(self) -> str:
        formats = ", ".join(suffix[1:].upper() for suffix in self._suffixes)
        return tr("office.choose", self._locale, formats=formats)

    def set_locale(self, locale: Locale) -> None:
        super().set_locale(locale)
        self._dropzone.set_text(self.title(), "")
        self._compact_button.setText(tr("office.change", locale))

    def _browse_directly(self) -> None:
        settings = self._settings or AppSettings()
        filters = " ".join(f"*{s} *{s.upper()}" for s in self._suffixes)
        name, _ = QFileDialog.getOpenFileName(
            self, self.title(), open_dialog_directory(settings), f"{self.title()} ({filters})"
        )
        if name:
            settings.set_last_open_dir(Path(name).parent)
            self.accept_paths([Path(name)])

    def accept_paths(self, paths: list[Path]) -> None:
        if paths and self.isEnabled():
            self.paths_selected.emit(paths)


class OfficePdfPage(QWidget):
    back_requested = Signal()
    job_completed = Signal(object)
    output_pdf_requested = Signal(object)

    def __init__(
        self, kind: OfficeKind, locale: Locale = "en", settings: AppSettings | None = None
    ) -> None:
        super().__init__()
        self._kind = kind
        self._locale = locale
        self._settings = settings or AppSettings()
        self._source: Path | None = None
        self._digest = b""
        self._result: JobResult | None = None
        self._job_runner = OfficeRunner(self)
        self._job_runner.finished.connect(self._finished)

        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._description = QLabel()
        self._description.setObjectName("HelpText")
        self._description.setWordWrap(True)
        self._sources = SurfacePanel(role="primary")
        layout = QVBoxLayout(self._sources)
        layout.setContentsMargins(*(SPACING["md"],) * 4)
        layout.setSpacing(SPACING["sm"])
        self._input = _OfficeInput(kind, locale, self._settings)
        self._input.paths_selected.connect(self.add_files)
        self._name = QLabel()
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._name.setWordWrap(True)
        self._name.setMinimumWidth(0)
        self._name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._limits = QLabel()
        self._limits.setWordWrap(True)
        self._limits.setObjectName("HelpText")
        layout.addWidget(self._input)
        layout.addWidget(self._name)
        layout.addWidget(self._limits)
        self._sheet_box = QWidget()
        sheet_layout = QVBoxLayout(self._sheet_box)
        sheet_layout.setContentsMargins(0, 0, 0, 0)
        self._title = QLabel()
        self._sheets = QListWidget()
        self._sheets.setMinimumHeight(128)
        self._sheets.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self._sheets.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._sheets.itemChanged.connect(self._changed)
        self._all = SecondaryButton()
        self._all.clicked.connect(lambda: self._check_all(True))
        self._none = SecondaryButton()
        self._none.clicked.connect(lambda: self._check_all(False))
        row = QHBoxLayout()
        self._title.setWordWrap(True)
        sheet_layout.addWidget(self._title)
        row.addWidget(self._all)
        row.addWidget(self._none)
        row.addStretch(1)
        sheet_layout.addLayout(row)
        sheet_layout.addWidget(self._sheets, 1)
        self._fit = QCheckBox()
        self._fit.toggled.connect(self._changed)
        sheet_layout.addWidget(self._fit)
        self._calc = QLabel()
        self._calc.setWordWrap(True)
        sheet_layout.addWidget(self._calc)
        layout.addWidget(self._sheet_box, 1)
        layout.addStretch()

        self._output = OutputTargetField(
            "file", locale, neutral_names=self._settings.neutral_output_names()
        )
        self._output.changed.connect(self._changed)
        self._action_bar = ToolActionBar(locale)
        self._action_bar.set_action_text_key("create.action")
        self._action_bar.returned.connect(self._update_state)
        self._action_bar.action_requested.connect(self._start)
        self._action_bar.cancel_requested.connect(self._job_runner.cancel)
        self._action_bar.open_pdf_requested.connect(self.output_pdf_requested.emit)
        install_page_tool_layout(
            self,
            back=self._back,
            header=(self._description,),
            pages=self._sources,
            side_panels=(self._output, self._action_bar),
        )
        self.set_locale(locale)

    def set_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        if context and context.active_document is None and context.input_files:
            self.add_files(list(context.input_files))

    def busy_document_paths(self) -> tuple[Path, ...]:
        return (self._source,) if self._source and self._job_runner.is_running() else ()

    def accept_paths(self, paths: list[Path]) -> None:
        self.add_files(paths)

    def add_files(self, paths: list[Path]) -> None:
        if not paths or self._job_runner.is_running():
            return
        if len(paths) != 1 or paths[0].suffix.lower() not in OFFICE_SUFFIXES[self._kind]:
            self._result = None
            self._action_bar.show_error(tr("office.error.invalid", self._locale))
            return
        self._source = paths[0]
        self._digest = b""
        self._sheets.clear()
        self._fit.setChecked(False)
        self._name.setText(self._source.name)
        self._output.propose(
            proposed_output_directory(self._source, self._settings),
            self._source.stem,
            output_suffix("create_pdf", self._locale),
        )
        self._changed()
        if self._kind == "excel":
            self._job_runner.submit(OfficeRequest(self._kind, self._source))
            self._action_bar.set_running(tr("office.inspect", self._locale))
            self._update_state()

    def _check_all(self, checked: bool) -> None:
        with QSignalBlocker(self._sheets):
            for i in range(self._sheets.count()):
                self._sheets.item(i).setCheckState(
                    Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
                )
        self._changed()

    def _selection(self) -> tuple[int, ...]:
        return tuple(
            i
            for i in range(self._sheets.count())
            if self._sheets.item(i).checkState() == Qt.CheckState.Checked
        )

    def _blocker(self) -> str:
        if self._source is None:
            return self._input.title()
        if self._kind == "excel" and not self._selection():
            return tr("office.error.select", self._locale)
        output = self._output.path()
        if output is None:
            return tr("tool.required.output", self._locale)
        if os.path.lexists(output):
            return tr("convert.required.output_exists", self._locale)
        return ""

    def _changed(self, *_args: object) -> None:
        self._result = None
        self._action_bar.clear_result()
        self._update_state()

    def _update_state(self) -> None:
        self._input.set_loaded(self._source is not None)
        self._name.setVisible(self._source is not None)
        self._sheet_box.setVisible(bool(self._digest))
        enabled = not self._job_runner.is_running()
        self._sources.setEnabled(enabled)
        self._output.setEnabled(enabled)
        self._action_bar.set_blocker(self._blocker())

    def _start(self) -> None:
        if self._job_runner.is_running() or self._blocker() or self._source is None:
            self._update_state()
            return
        self._result = None
        self._job_runner.submit(
            OfficeRequest(
                self._kind,
                self._source,
                self._output.path(),
                self._digest,
                self._selection(),
                fit_width=self._fit.isChecked(),
            )
        )
        self._action_bar.set_running(tr("office.progress", self._locale))
        self._update_state()

    def _finished(self) -> None:
        result = self._job_runner.take_result()
        if isinstance(result, SheetInventory):
            self._digest = result.digest
            with QSignalBlocker(self._sheets):
                for name in result.names:
                    item = QListWidgetItem(name)
                    item.setCheckState(Qt.CheckState.Checked)
                    self._sheets.addItem(item)
            self._action_bar.finish_inspection("", success=True)
        elif isinstance(result, JobResult):
            if result.success:
                self._output.refresh()
                open_output_folder_if_requested(self._settings, result)
            if self._kind == "excel" and not self._digest:
                self._source = None
                self._output.clear()
            else:
                self.job_completed.emit(result)
            self._result = result
            self._action_bar.finish(result, job_result_message(result, self._locale, "office"))
        self._update_state()

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        self._back.setText(tr("button.back", locale))
        self._description.setText(tr("office.help", locale))
        self._limits.setText(tr("office.limits", locale))
        self._title.setText(tr("office.sheets", locale))
        self._sheets.setAccessibleName(self._title.text())
        self._all.setText(tr("office.all", locale))
        self._none.setText(tr("office.none", locale))
        self._fit.setText(tr("office.fit", locale))
        self._calc.setText(tr("office.calc", locale))
        for component in (self._input, self._output, self._action_bar):
            component.set_locale(locale)
        if self._result is not None:
            self._action_bar.finish(
                self._result, job_result_message(self._result, locale, "office")
            )
        self._update_state()
