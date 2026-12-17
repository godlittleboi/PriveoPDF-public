"""Build one PDF in user-defined order with the existing isolated tools."""

from __future__ import annotations

from PySide6.QtCore import QRegularExpression, QSignalBlocker, QTimer
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.composition import MAX_STEPS, STEP_KINDS, Plan, Step, plan_steps
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.errors import PdfModError
from priveopdf.domain.jobs import MAX_FIRST_NUMBER, NUMBER_POSITIONS, JobResult
from priveopdf.domain.presets import read_presets, store_presets, valid_name
from priveopdf.ui.components import (
    SecondaryButton,
    job_result_message,
    open_output_folder_if_requested,
    proposed_output_directory,
)
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.i18n_compose import COMPOSE
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.merge_pdf_page import MergePdfPage
from priveopdf.workers.composition import Composition


def step_label(step: Step, locale: Locale) -> str:
    """Show the same operation and settings in Composer and the queue."""
    name = tr("compose." + step.kind, locale)
    if step.kind == "numbers":
        name += f" · {step.first} · " + tr("watermark.position." + step.position, locale)
        if step.total:
            name += " · " + tr("watermark.number_total", locale)
    if step.kind == "rotate":
        name += f" · {step.angle}°"
    if step.pages:
        name += " · " + step.pages
    return name


class ComposePdfPage(MergePdfPage):
    """Reuse the ordered inputs, preloading rules, source checks and job lifecycle of Merge."""

    def __init__(self, locale: Locale = "en", settings: AppSettings | None = None) -> None:
        self._built = False
        self._steps: list[Step] = []
        self._run: Composition | None = None
        self._editing = False
        super().__init__(locale, settings)
        self._build_steps()
        self._action_bar.cancel_requested.connect(self._cancel)
        self._built = True
        self.set_locale(locale)

    def _label(self, key: str, **values: object) -> str:
        return COMPOSE[self._locale]["compose." + key].format(**values)

    def _build_steps(self) -> None:
        self._editor = QWidget()
        layout = QVBoxLayout(self._editor)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING["sm"])
        self._help = QLabel()
        self._help.setObjectName("HelpText")
        self._help.setWordWrap(True)
        layout.addWidget(self._help)
        self._presets = QComboBox()
        self._save = SecondaryButton()
        self._load = SecondaryButton()
        self._delete = SecondaryButton()
        presets = QHBoxLayout()
        presets.addWidget(self._presets, 1)
        for control, callback in (
            (self._save, self._save_plan),
            (self._load, self._load_plan),
            (self._delete, self._forget_plan),
        ):
            presets.addWidget(control)
            control.clicked.connect(callback)
        self._presets.currentIndexChanged.connect(self._update_presets)
        layout.addLayout(presets)
        self._kind = QComboBox()
        for kind in STEP_KINDS:
            self._kind.addItem("", kind)
        self._kind.setCurrentIndex(self._kind.findData("keep"))
        self._add = SecondaryButton()
        self._add.clicked.connect(self._add_step)
        top = QHBoxLayout()
        top.addWidget(self._kind, 1)
        top.addWidget(self._add)
        layout.addLayout(top)
        self._step_list = QListWidget()
        self._step_list.currentRowChanged.connect(self._selection)
        self._step_list.setAlternatingRowColors(True)
        self._up = SecondaryButton()
        self._down = SecondaryButton()
        self._remove = SecondaryButton()
        self._up.clicked.connect(lambda: self._move(-1))
        self._down.clicked.connect(lambda: self._move(1))
        self._remove.clicked.connect(self._remove_step)
        buttons = QVBoxLayout()
        for button in (self._up, self._down, self._remove):
            buttons.addWidget(button)
        row = QHBoxLayout()
        row.addWidget(self._step_list, 1)
        row.addLayout(buttons)
        layout.addLayout(row)
        self._pages = QLineEdit()
        self._pages.setMaxLength(256)
        self._pages.setValidator(
            QRegularExpressionValidator(QRegularExpression("[0-9, -]*"), self._pages)
        )
        self._angle = QComboBox()
        for angle in (90, 180, 270):
            self._angle.addItem(f"{angle}°", angle)
        self._first = QSpinBox()
        self._first.setRange(1, MAX_FIRST_NUMBER)
        self._position = QComboBox()
        for position in NUMBER_POSITIONS:
            self._position.addItem("", position)
        self._total = QCheckBox()
        editor = QHBoxLayout()
        for widget in (self._pages, self._angle, self._first, self._position, self._total):
            editor.addWidget(widget)
        layout.addLayout(editor)
        self._pages.textChanged.connect(self._edit_step)
        self._angle.currentIndexChanged.connect(self._edit_step)
        self._first.valueChanged.connect(self._edit_step)
        self._position.currentIndexChanged.connect(self._edit_step)
        self._total.toggled.connect(self._edit_step)
        panel = self._file_panel.layout()
        if not isinstance(panel, QVBoxLayout):
            raise TypeError("missing input panel")
        panel.insertWidget(panel.indexOf(self._output), self._editor)
        height = self.fontMetrics().lineSpacing()
        self._file_list.setMinimumHeight(height * 4)
        self._file_list.setMaximumHeight(height * 9)
        self._step_list.setMaximumHeight(height * 11)

    def set_locale(self, locale: Locale) -> None:
        super().set_locale(locale)
        if not self._built:
            return
        self._description_label.setText(self._label("description"))
        self._help.setText(self._label("help"))
        self._action_bar.set_action_text_key("compose.action")
        self._action_bar.action_button().setText(self._label("action").upper())
        self._file_list.setAccessibleName(self._label("files"))
        self._step_list.setAccessibleName(self._label("steps"))
        self._kind.setAccessibleName(self._label("kind"))
        for index, kind in enumerate(STEP_KINDS):
            self._kind.setItemText(index, self._label(kind))
        self._add.setText(self._label("add"))
        self._save.setText(self._label("save"))
        self._load.setText(self._label("load"))
        self._delete.setText(self._label("delete"))
        self._presets.setAccessibleName(self._label("presets"))
        self._list_plans(self._presets.currentData())
        self._angle.setAccessibleName(self._label("angle"))
        self._first.setAccessibleName(tr("watermark.start", locale))
        self._first.setPrefix(tr("watermark.start", locale) + " ")
        self._position.setAccessibleName(tr("watermark.position.label", locale))
        self._total.setText(tr("watermark.number_total", locale))
        for index, position in enumerate(NUMBER_POSITIONS):
            self._position.setItemText(index, tr("watermark.position." + position, locale))
        for button, name in ((self._up, "up"), (self._down, "down"), (self._remove, "remove")):
            button.setText(tr("button." + name, locale))
            button.setAccessibleName(self._label("steps") + " · " + button.text())
        self._selection(self._step_list.currentRow())
        self._update_action_state()

    def _list_plans(self, name: str | None = None) -> None:
        self._presets.clear()
        self._presets.addItem(self._label("presets"), None)
        for key in read_presets(self._settings.composition_presets()):
            self._presets.addItem(key, key)
        if name:
            self._presets.setCurrentIndex(max(0, self._presets.findData(name)))
        self._update_presets()

    def _update_presets(self) -> None:
        self._load.setEnabled(self._presets.currentIndex() > 0)
        self._delete.setEnabled(self._presets.currentIndex() > 0)

    def _save_plan(self) -> None:
        if self._plan().issue:
            return
        name, ok = QInputDialog.getText(self, self._label("save"), self._label("name"))
        if not ok:
            return
        name = name.strip()
        values = read_presets(self._settings.composition_presets())
        if (
            not valid_name(name)
            or name.casefold() in {s.casefold() for s in values}
            or len(values) >= 30
        ):
            QMessageBox.warning(self, self._label("save"), self._label("invalid_name"))
            return
        values[name] = tuple(self._steps)
        self._settings.set_composition_presets(store_presets(values))
        self._list_plans(name)

    def _confirm(self, key: str) -> bool:
        buttons = QMessageBox.StandardButton
        return (
            QMessageBox.question(
                self, self._label("presets"), self._label(key), buttons.Yes | buttons.No, buttons.No
            )
            == buttons.Yes
        )

    def _load_plan(self) -> None:
        steps = read_presets(self._settings.composition_presets()).get(self._presets.currentData())
        if steps and (not self._steps or self._confirm("replace")):
            self._steps = list(steps)
            self._refresh(0)

    def _forget_plan(self) -> None:
        name = self._presets.currentData()
        values = read_presets(self._settings.composition_presets())
        if name in values and self._confirm("forget"):
            del values[name]
            self._settings.set_composition_presets(store_presets(values))
            self._list_plans()

    def set_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        if not self._job_runner.is_running():
            self._steps.clear()
            self._step_list.clear()
        super().set_tool_launch_context(context)

    def _propose_output(self) -> None:
        files = self._input_files()
        first = files[0] if files else None
        if self._output_source == first:
            return
        self._output_source = first
        if first is None:
            self._output.clear()
        else:
            directory = proposed_output_directory(first, self._settings)
            self._output.propose(directory, first.stem, self._label("suffix"))

    def _list_changed(self) -> None:
        super()._list_changed()
        if self._built and not self._steps:
            self._kind.setCurrentIndex(
                self._kind.findData("merge" if self._file_list.count() > 1 else "keep")
            )

    def _add_step(self) -> None:
        if len(self._steps) >= MAX_STEPS:
            return
        self._steps.append(Step(self._kind.currentData()))
        self._refresh(len(self._steps) - 1)
        if self._steps[-1].kind == "merge":
            self._kind.setCurrentIndex(self._kind.findData("keep"))
        QTimer.singleShot(0, self, self._reveal_step)

    def _reveal_step(self) -> None:
        scroll = self.findChild(QScrollArea)
        if scroll is not None:
            scroll.ensureWidgetVisible(self._editor)
        if self._pages.isVisible():
            self._pages.setFocus()

    def _move(self, offset: int) -> None:
        row = self._step_list.currentRow()
        target = row + offset
        if row >= 0 and 0 <= target < len(self._steps):
            self._steps.insert(target, self._steps.pop(row))
            self._refresh(target)

    def _remove_step(self) -> None:
        row = self._step_list.currentRow()
        if row >= 0:
            self._steps.pop(row)
            self._refresh(min(row, len(self._steps) - 1))

    def _refresh(self, row: int) -> None:
        with QSignalBlocker(self._step_list):
            self._step_list.clear()
            for step in self._steps:
                self._step_list.addItem(self._label(step.kind))
            self._step_list.setCurrentRow(row)
        self._selection(row)
        self._changed()

    def _selection(self, row: int) -> None:
        self._editing = True
        step = self._steps[row] if 0 <= row < len(self._steps) else None
        kind = step.kind if step else ""
        self._up.setEnabled(row > 0)
        self._down.setEnabled(0 <= row < len(self._steps) - 1)
        self._remove.setEnabled(step is not None)
        self._pages.setVisible(kind in ("keep", "remove", "rotate"))
        hint = self._label("all" if kind == "rotate" else "pages")
        self._pages.setPlaceholderText(hint)
        self._pages.setAccessibleName(hint)
        self._angle.setVisible(kind == "rotate")
        for widget in (self._first, self._position, self._total):
            widget.setVisible(kind == "numbers")
        if step:
            self._pages.setText(step.pages)
            self._angle.setCurrentIndex(self._angle.findData(step.angle))
            self._first.setValue(step.first)
            self._position.setCurrentIndex(self._position.findData(step.position))
            self._total.setChecked(step.total)
        self._editing = False

    def _edit_step(self) -> None:
        row = self._step_list.currentRow()
        if self._editing or row < 0:
            return
        self._steps[row] = Step(
            self._steps[row].kind,
            self._pages.text(),
            self._angle.currentData(),
            self._first.value(),
            self._position.currentData(),
            self._total.isChecked(),
        )
        self._changed()

    def _changed(self) -> None:
        self._action_bar.clear_result()
        self._update_action_state()

    def _counts(self) -> tuple[int, ...]:
        return tuple(self._page_counts.get(str(path), 0) for path in self._input_files())

    def _plan(self) -> Plan:
        return plan_steps(self._counts(), tuple(self._steps))

    def _summary(self, index: int, step: Step, plan: Plan) -> str:
        name = step_label(step, self._locale)
        if index < len(plan.counts):
            return self._label("row", index=index, name=name, count=plan.counts[index])
        return f"{index}. {name}"

    def _reason(self, plan: Plan) -> str:
        if problem := self._source_check.blocker_text():
            return problem
        if self._source_check.has_signature():
            return self._label("signed")
        if any(self._source_check.is_stale(p) for p in self._input_files()):
            return self._label("source")
        if plan.issue:
            return self._label(
                plan.issue, index=plan.index, count=plan.counts[-1] if plan.counts else 0
            )
        output = self._output.path()
        if output is None:
            return tr("tool.required.output", self._locale)
        if output.exists() or output.is_symlink():
            return tr("convert.required.output_exists", self._locale)
        return ""

    def _update_action_state(self) -> None:
        super()._update_action_state()
        if not self._built:
            return
        self._editor.setEnabled(not self._job_runner.is_running())
        self._add.setEnabled(len(self._steps) < MAX_STEPS)
        plan = self._plan()
        self._save.setEnabled(not plan.issue)
        for index, step in enumerate(self._steps, 1):
            item = self._step_list.item(index - 1)
            summary = self._summary(index, step, plan)
            item.setText(summary)
            item.setToolTip(summary)
        self._action_bar.set_blocker(self._reason(plan))

    def _start_merge(self) -> None:
        plan = self._plan()
        output = self._output.path()
        if self._run is not None or self._reason(plan) or output is None:
            self._update_action_state()
            return
        try:
            self._run = Composition(
                tuple(self._input_files()),
                self._counts(),
                tuple(self._steps),
                output,
            )
        except (ValueError, OSError, PdfModError):
            self._action_bar.show_error(self._label("generic"))
            return
        self._action_bar.set_running(self._label("action"), expected_pages=plan.counts[-1])
        self._next()

    def _next(self) -> None:
        run = self._run
        if run is None:
            return
        try:
            self._job_runner.start(run.next_job())
        except (ValueError, TypeError, OSError, PdfModError):
            self._finish(JobResult(False, (), (), "Composition failed", "input_path_error"))
            return
        self._merge_progress(0, 1)
        self._update_action_state()

    def _merge_progress(self, done: int, total: int) -> None:
        run = self._run
        if run is None:
            return
        n = len(run.steps)
        name = (
            self._label("publish")
            if run.publishing
            else self._label(
                "progress",
                index=run.index + 1,
                total=n,
                name=self._label(run.steps[run.index].kind),
            )
        )
        self._action_bar.set_progress(
            run.index * 100 + done * 100 // max(1, total), (n + 1) * 100, name
        )

    def _cancel(self) -> None:
        if self._run:
            self._run.cancelled = True

    def shutdown(self) -> bool:
        self._cancel()
        stopped = self._job_runner.shutdown()
        if stopped and self._run is not None:
            try:
                self._run.close()
            except OSError:
                return False
            self._run = None
        return stopped

    def _merge_finished(self, result: JobResult) -> None:
        if not self._run:
            return
        try:
            last = self._run.advance(result)
        except (ValueError, OSError, PdfModError):
            last = JobResult(False, (), (), "Composition failed", "output_write_error")
        if last is None:
            self._next()
        else:
            self._finish(last)

    def _finish(self, result: JobResult) -> None:
        run, self._run = self._run, None
        if run is None:
            return
        message = job_result_message(result, self._locale)
        if message == tr("job.error.generic", self._locale):
            message = self._label("generic")
        if result.success:
            self._output.refresh()
            if run.skipped:
                message += "\n" + self._label("skipped")
        elif result.technical_detail == "compression_no_gain":
            message = self._label("no_gain")
        elif not run.publishing and result.technical_detail != "user_cancelled":
            message = self._label("failed", index=run.index + 1, message=message)
        try:
            run.close()
        except OSError:
            message += "\n" + self._label("clean")
        self._action_bar.finish(result, message, page_count=run.plan.counts[-1])
        self._update_action_state()
        if result.success:
            open_output_folder_if_requested(self._settings, result)
        self.job_completed.emit(result)
