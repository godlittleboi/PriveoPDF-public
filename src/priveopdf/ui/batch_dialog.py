"""Prepare independent actions on the foreground tool and review them before execution."""

from __future__ import annotations

import os
import re
from contextlib import suppress
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.composition import MAX_SOURCES, Plan
from priveopdf.domain.jobs import (
    ConversionFormat,
    ConversionOptions,
    InsertPagesOptions,
    JobRequest,
    JobResult,
    OperationType,
    SignOptions,
    SplitOptions,
)
from priveopdf.domain.presets import read_presets
from priveopdf.ui.components import (
    ElidedLabel,
    GhostButton,
    SecondaryButton,
    ToolActionBar,
    job_result_message,
    suggest_output_path,
)
from priveopdf.ui.components.pdf_input import choose_pdf_files
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.tool_pages.compose_pdf_page import step_label
from priveopdf.ui.tool_pages.ocr_batch import quality_message
from priveopdf.ui.tool_pages.password_pdf_page import PasswordPdfPage
from priveopdf.ui.tool_specs import TOOL_SPECS_BY_KEY
from priveopdf.utils.secure_paths import portable_filename_stem
from priveopdf.workers.batch import LIMIT, Entry, Executor, Workflow
from priveopdf.workers.composition import InvalidComposition
from priveopdf.workers.local_tasks import LocalError, fingerprint
from priveopdf.workers.office_conversion import OFFICE_SUFFIXES, OfficeKind, OfficeRequest

_SERIES_NAME = re.compile(r"(.+)_(?:page-[0-9]+\.(?:png|jpg)|(?:part|pages)-[0-9-]+\.pdf)")
_IMAGES: tuple[ConversionFormat, ...] = ("png", "jpg")
_EXPORTS: tuple[ConversionFormat, ...] = ("docx", "xlsx", "pptx", "odt", "ods", "odp")


def capture(key: str, page: Any) -> list[Entry]:
    """Capture only validated actions. Never change a reviewed visual job's input."""
    if page is None:
        return []
    if key == "view" and page._current_path:
        return [Entry("inspect_count", (page._current_path,), None, "inspect")]
    if key == "compare_pdf":
        paths = tuple(side.path for side in page._sides if side.path)
        return [Entry("batch_compare", paths, None, "compare")] if len(paths) == 2 else []
    bar = getattr(page, "_action_bar", None)
    if not bar or not bar.action_button().isEnabled() or bar.is_running():
        return []
    if getattr(page, "_blocker", lambda: "")():
        return []
    if getattr(page, "_verifying", False):
        return [
            Entry(
                "batch_verify",
                (page._input_path,),
                None,
                "verify",
                expected_fingerprint=page.expected_fingerprint(),
            )
        ]
    if key == "ocr_pdf" and page._batch_paths:
        return [
            Entry(key, (item.source,), item.output, item.request(page.selected_languages()))
            for item in page._batch_items
        ]
    target = page._output.path()
    if not target or page._output.replacing():
        return []
    if key == "create_from_pages":
        if page._reason(page._plan()):
            return []
        return [Entry(key, tuple(page._input_files()), target, Workflow(tuple(page._steps)))]
    if key in ("word_to_pdf", "excel_to_pdf", "powerpoint_to_pdf"):
        selected = page._selection()
        office = OfficeRequest(
            page._kind,
            page._source,
            target,
            page._digest,
            selected,
            fit_width=page._kind == "excel" and page._fit.isChecked(),
        )
        names: tuple[str, ...] = ()
        all_visible = False
        if office.kind == "excel":
            if not selected or not office.digest:
                return []
            all_visible = len(selected) == page._sheets.count()
            if not all_visible:
                names = tuple(page._sheets.item(i).text() for i in selected)
        return [Entry(key, (office.source,), target, office, all_visible, sheet_names=names)]
    job = (
        JobRequest(
            OperationType.MERGE_PDFS,
            tuple(page._input_files()),
            target.parent,
            {"output_path": target},
        )
        if key == "merge"
        else page._build_job()
    )
    if not isinstance(job, JobRequest):
        return []
    all_pages = (key == "convert_pdf" and not page._pages_input.text().strip()) or (
        key == "rotate" and page._target_combo.currentData() == "all"
    )
    at_end = key == "blank_page" and page._position.currentData() == "end"
    split_size = 0
    if key == "split":
        mode = page._split_mode_key()
        if mode == "every_n":
            split_size = page._split_size.value()
        elif mode == "single_pages":
            split_size = 1
    destination = job.options.get("output_path")
    if destination is not None and not isinstance(destination, Path):
        raise ValueError("output")
    return [
        Entry(
            key, job.input_files, destination, job, all_pages, split_size=split_size, at_end=at_end
        )
    ]


class BatchThread(QThread):
    stepped = Signal(int, object)
    started_item = Signal(int)

    def __init__(self, parent: QWidget, entries: tuple[Entry, ...]):
        super().__init__(parent)
        self.executor = Executor()
        self.entries = entries

    def run(self) -> None:
        for index, entry in enumerate(self.entries):
            if self.executor.stopped:
                break
            self.started_item.emit(index)
            try:
                result = self.executor.run(entry)
            except InvalidComposition as exc:
                result = exc.plan
            except LocalError as exc:
                result = str(exc)
            except Exception:
                result = "failed"
            self.stepped.emit(index, result)


class BatchDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        settings: AppSettings,
        items: list[Entry],
        key: str,
        page: QWidget | None,
        document: Path | None = None,
    ):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._locale: Locale = locale
        self._settings = settings
        self._items = items
        self._thread: BatchThread | None = None
        self._history: list[str] = []
        self._log: list[str] = []
        self._passed = 0
        self._unfinished: dict[int, Entry] = {}
        self._shared: tuple[Path, ...] = ()
        self._shared_stamps: tuple[tuple[int, ...], ...] = ()
        self._page = page
        self._unprepared = "batch_plan_error"
        self._key = key
        self._document = document
        self.setWindowTitle(self._label("queue"))
        layout = QVBoxLayout(self)
        self._note(layout, "batch_note")
        row = QHBoxLayout()
        self._add = SecondaryButton(self._label("batch_current"))
        self._again = SecondaryButton(self._label("batch_more"))
        self._add.clicked.connect(self._capture)
        self._again.clicked.connect(self._repeat)
        row.addWidget(self._add)
        row.addWidget(self._again)
        layout.addLayout(row)
        if key == "dashboard" or (not page and not document):
            self._add.hide()
            self._again.hide()
        self._actions = QGridLayout()
        self._actions.setColumnStretch(0, 1)
        self._quick = QComboBox()
        self._quick.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._quick.setAccessibleName(self._label("batch_label"))
        for action in (
            "batch_compress",
            "batch_text",
            "batch_split",
            "batch_clean",
            "copy",
            "inspect_count",
            "batch_verify",
            "batch_office",
        ):
            self._quick.addItem(self._label(action), action)
        for fmt in (*_IMAGES, *_EXPORTS):
            self._quick.addItem("PDF → " + tr(f"convert.format.{fmt}", self._locale), fmt)
        self._plans = read_presets(settings.composition_presets())
        for name, steps in self._plans.items():
            if sum(s.kind == "merge" for s in steps) <= 1:
                self._quick.addItem(self._label("batch_plan") + " · " + name, ("plan", name))
        self._attachments = SecondaryButton(self._label("batch_attachments"))
        self._attachments.clicked.connect(self._pick_attachments)
        self._shared_names = ElidedLabel()
        self._shared_names.setTextFormat(Qt.TextFormat.PlainText)
        self._choose = SecondaryButton(self._label("batch_add"))
        self._choose.clicked.connect(self._select)
        self._actions.addWidget(self._quick, 0, 0)
        self._actions.addWidget(self._attachments, 0, 1)
        self._actions.addWidget(self._shared_names, 1, 0)
        layout.addLayout(self._actions)
        self._quick.currentIndexChanged.connect(self._quick_changed)
        self._quick_changed()
        self._header = QLabel()
        self._header.setObjectName("SectionTitle")
        layout.addWidget(self._header)
        self._list = QListWidget()
        self._list.setAccessibleName(self.windowTitle())
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._list.currentRowChanged.connect(self._detail)
        layout.addWidget(self._list, 5)
        self._details = QPlainTextEdit()
        self._details.setReadOnly(True)
        self._details.setTabChangesFocus(True)
        self._details.setAccessibleName(self._label("result"))
        self._details.setPlaceholderText(self._label("batch_select"))
        layout.addWidget(self._details, 4)
        row = QHBoxLayout()
        self._remove = GhostButton(self._label("batch_remove"))
        self._remove.clicked.connect(self._drop)
        self._clear = GhostButton(self._label("batch_clear"))
        self._clear.clicked.connect(self._empty)
        row.addWidget(self._remove)
        row.addWidget(self._clear)
        self._retry = SecondaryButton(self._label("batch_retry"))
        self._retry.clicked.connect(lambda: self._append(list(self._unfinished.values())))
        row.addWidget(self._retry)
        row.addStretch()
        close = GhostButton(tr("options.close", locale))
        close.clicked.connect(self.reject)
        row.addWidget(close)
        layout.addLayout(row)
        self._note(layout, "batch_help")
        self._bar = ToolActionBar(locale)
        self._bar.set_action_text_key("extra.batch_run")
        self._bar.action_requested.connect(self._start)
        self._bar.cancel_requested.connect(self._cancel)
        layout.addWidget(self._bar)
        self.resize(740, 630)
        self._refresh()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        if current := self._list.currentItem():
            self._list.scrollToItem(current)

    def _label(self, key: str, **parts: object) -> str:
        return tr("extra." + key, self._locale, **parts)

    def _note(self, layout: QVBoxLayout, key: str) -> None:
        label = QLabel(self._label(key))
        label.setWordWrap(True)
        label.setObjectName("HelpText")
        layout.addWidget(label)

    def _name(self, entry: Entry) -> str:
        request = entry.request
        if isinstance(request, Workflow) and request.name:
            return self._label("batch_plan") + " · " + request.name
        if isinstance(request, JobRequest) and isinstance(request.options, SignOptions):
            profile = "cert.pades" if request.options.pades else "cert.cms"
            name = tr("tool.sign_pdf.title", self._locale) + " · " + tr(profile, self._locale)
            if request.options.visible_page:
                page = tr("thumbnails.page_label", self._locale, page=request.options.visible_page)
                position = tr("watermark.position." + request.options.position, self._locale)
                name += f" · {page} · {position}"
            return name
        if isinstance(request, JobRequest) and isinstance(request.options, ConversionOptions):
            return "PDF → " + request.options.output_format.upper()
        spec = TOOL_SPECS_BY_KEY.get(entry.tool)
        return tr(spec.title_key, self._locale) if spec else self._label(entry.tool)

    def _prepared(self) -> list[Entry]:
        self._unprepared = "batch_plan_error"
        try:
            if self._key == "document" and self._document:
                return [Entry("inspect_count", (self._document,), None, "inspect")]
            return capture(self._key, self._page)
        except (KeyError, ValueError, AttributeError, TypeError, OSError, LocalError) as exc:
            if str(exc) == "too_large":
                self._unprepared = "too_large"
            return []

    def _capture(self) -> None:
        self._append(self._prepared())

    def _append(self, new: list[Entry]) -> None:
        if not new:
            self._bar.show_error(self._label(self._unprepared))
            return
        if len(self._items) + len(new) > LIMIT:
            self._bar.show_error(self._label("limit"))
            return
        targets = [path for e in self._items + new if (path := e.target or e.series_base)]
        if len(set(targets)) != len(targets):
            self._bar.show_error(self._label("collision"))
            return
        self._items.extend(new)
        if isinstance(self._page, PasswordPdfPage) and any(
            isinstance(item.request, JobRequest)
            and item.request.operation == OperationType.SIGN_PDF
            for item in new
        ):
            # The reviewed request now lives only in the queue. A second
            # signature requires fresh credentials and consent in the tool.
            self._page._clear_passwords()
            self._page._clear_certificate()
        self._refresh()

    def _quick_changed(self) -> None:
        self._shared = ()
        self._shared_stamps = ()
        action = self._quick.currentData()
        merge = isinstance(action, tuple) and any(
            step.kind == "merge" for step in self._plans[action[1]]
        )
        self._quick.setToolTip(self._quick.currentText())
        self._actions.addWidget(self._choose, int(merge), 1)
        self._attachments.setVisible(merge)
        self._shared_names.setVisible(merge)
        self._shared_names.setText(self._label("batch_shared"))
        self._choose.setEnabled(not merge)
        self._choose.setText(
            self._label(
                "batch_main"
                if merge
                else "batch_files"
                if action == "batch_office"
                else "batch_add"
            )
        )

    def _pick_attachments(self) -> None:
        paths = choose_pdf_files(self, multiple=True, locale=self._locale, settings=self._settings)
        if not paths:
            return
        self._quick_changed()
        if len(paths) >= MAX_SOURCES:
            self._bar.show_error(tr("compose.limit", self._locale))
            return
        stamps: tuple[tuple[int, ...], ...] = ()
        for path in paths:
            try:
                stamps += (fingerprint(path),)
            except (OSError, LocalError) as exc:
                self._refuse(path, "too_large" if str(exc) == "too_large" else "source")
                return
        if len(set(stamps)) != len(stamps):
            self._bar.show_error(self._label("batch_duplicate"))
            return
        self._shared = tuple(paths)
        self._shared_stamps = stamps
        self._shared_names.setText(" + ".join(p.name for p in paths))
        self._choose.setEnabled(True)
        self._bar.clear_result()

    def _confirm(self, message: str) -> bool:
        buttons = QMessageBox.StandardButton
        return (
            QMessageBox.question(
                self, self.windowTitle(), message, buttons.Yes | buttons.No, buttons.No
            )
            == buttons.Yes
        )

    def _select(self) -> None:
        action = self._quick.currentData()
        if action == "batch_office":
            filters = " ".join(
                "*" + ext for suffixes in OFFICE_SUFFIXES.values() for ext in suffixes
            )
            paths, _ = QFileDialog.getOpenFileNames(
                self, self._label("batch_files"), "", f"Office ({filters})"
            )
            sources = [Path(file) for file in paths]
            if sources and not self._confirm(self._label("batch_office_confirm")):
                return
        else:
            sources = choose_pdf_files(
                self, multiple=True, locale=self._locale, settings=self._settings
            )
            if (
                sources
                and action in _EXPORTS
                and not self._confirm(
                    tr(f"convert.help.{action}", self._locale)
                    + "\n\n"
                    + self._label("batch_export_confirm")
                )
            ):
                return
        if sources:
            self._prepare_many(sources, None)

    def _repeat(self) -> None:
        ready = self._prepared()
        if len(ready) != 1 or not ready[0].reusable:
            self._bar.show_error(self._label("batch_plan_error"))
            return
        entry = ready[0]
        if isinstance(entry.request, OfficeRequest) or entry.tool in {"html_to_pdf", "create_pdf"}:
            extensions = (
                OFFICE_SUFFIXES[entry.request.kind]
                if isinstance(entry.request, OfficeRequest)
                else (entry.sources[0].suffix.lower(),)
            )
            filters = " ".join("*" + ext for ext in extensions)
            paths, _ = QFileDialog.getOpenFileNames(
                self, self._label("batch_more"), "", f"Files ({filters})"
            )
            sources = [Path(file) for file in paths if Path(file).suffix.lower() in extensions]
        else:
            sources = choose_pdf_files(
                self, multiple=True, locale=self._locale, settings=self._settings
            )
        if not sources:
            return
        message = self._label("batch_repeat")
        if isinstance(entry.request, OfficeRequest) and entry.request.kind == "excel":
            message = self._label(
                "batch_office_confirm" if entry.all_pages else "batch_subset_confirm"
            )
        elif isinstance(entry.request, Workflow) and len(entry.sources) > 1:
            message = self._label("batch_plan_merge", count=len(entry.sources) - 1)
        elif entry.tool == "merge":
            message = self._label("batch_merge", count=len(entry.sources) - 1)
        elif entry.tool == "insert":
            message = self._label("batch_insert")
        if self._confirm(message):
            self._prepare_many(sources, entry)

    def _prepare_many(self, sources: list[Path], example: Entry | None) -> None:
        if len(self._items) + len(sources) > LIMIT:
            self._bar.show_error(self._label("limit"))
            return
        action = self._quick.currentData()
        checking = example.request == "verify" if example else action == "batch_verify"
        read_only = (example is None and action in ("batch_verify", "inspect_count")) or (
            example is not None and example.request in ("verify", "compare", "inspect")
        )
        folder = (
            ""
            if read_only
            else QFileDialog.getExistingDirectory(
                self, self._label("queue"), str(sources[0].parent)
            )
        )
        if not folder and not read_only:
            return
        series = example.series_base is not None if example else action in (*_IMAGES, "batch_split")
        reserved = {item.target or item.series_base for item in self._items}

        def occupied(path: Path) -> bool:
            if series:
                return path.with_suffix("") in reserved
            # Answers "free" in a folder out of reach, where Path.exists raises.
            return path in reserved or os.path.lexists(path)

        new = []
        try:
            if series:
                # A previous export may have left only part of a series in the chosen folder.
                with suppress(OSError):  # The job itself says that the folder is out of reach.
                    for existing in Path(folder).iterdir():
                        match = _SERIES_NAME.fullmatch(existing.name)
                        if match:
                            reserved.add(existing.with_name(match[1]))
            for source in sources:
                if read_only:
                    if example is not None and example.request == "compare":
                        new.append(
                            Entry("batch_compare", (example.sources[0], source), None, "compare")
                        )
                        continue
                    new.append(
                        Entry(
                            "batch_verify" if checking else "inspect_count",
                            (source,),
                            None,
                            "verify" if checking else "inspect",
                            expected_fingerprint=example.expected_fingerprint if example else "",
                        )
                    )
                    continue
                ext = (
                    example.target.suffix
                    if example and example.target
                    else "." + action
                    if example is None and action in _EXPORTS
                    else ".txt"
                    if example is None and action == "batch_text"
                    else ".pdf"
                )
                target = suggest_output_path(
                    Path(folder),
                    portable_filename_stem(source.stem, max_bytes=160),
                    "_batch",
                    extension=ext,
                    neutral_names=self._settings.neutral_output_names(),
                    exists=occupied,
                )
                reserved.add(target.with_suffix("") if series else target)
                if example:
                    new.append(example.repeat(source, target, target.stem))
                elif action == "batch_office":
                    kind: OfficeKind | None = next(
                        (
                            key
                            for key, extensions in OFFICE_SUFFIXES.items()
                            if source.suffix.lower() in extensions
                        ),
                        None,
                    )
                    if not kind:
                        raise ValueError("unsupported file")
                    request = OfficeRequest(kind, source, target)
                    new.append(
                        Entry(
                            kind + "_to_pdf", (source,), target, request, all_pages=kind == "excel"
                        )
                    )
                elif action == "batch_split":
                    options = SplitOptions(page_groups=((1,),), base_name=target.stem)
                    job = JobRequest(
                        OperationType.SPLIT_BY_RANGES, (source,), target.parent, options
                    )
                    new.append(Entry("split", (source,), None, job, split_size=1))
                elif action in (*_IMAGES, *_EXPORTS):
                    # Executor recounts this PDF under isolation before export.
                    destination = None if series else target
                    conversion = ConversionOptions(
                        action, (1,), output_path=destination, base_name=target.stem
                    )
                    job = JobRequest(
                        OperationType.CONVERT_PDF, (source,), target.parent, conversion
                    )
                    new.append(Entry("convert_pdf", (source,), destination, job, all_pages=True))
                elif isinstance(action, tuple):
                    plan = Workflow(self._plans[action[1]], action[1])
                    entry = Entry("create_from_pages", (source, *self._shared), target, plan)
                    if entry.stamps[1:] != self._shared_stamps:
                        raise LocalError("changed")
                    new.append(entry)
                elif action in ("copy", "batch_text"):
                    new.append(
                        Entry(action, (source,), target, "copy" if action == "copy" else "text")
                    )
                elif action in ("batch_compress", "batch_clean"):
                    operation = (
                        OperationType.COMPRESS_PDF
                        if action == "batch_compress"
                        else OperationType.REMOVE_METADATA
                    )
                    job = JobRequest(operation, (source,), target.parent, {"output_path": target})
                    new.append(Entry(action, (source,), target, job))
                else:
                    raise ValueError("unsupported action")
        except LocalError as exc:
            self._refuse(source, str(exc), alone=not checking)
            return
        except (OSError, ValueError):
            self._bar.show_error(self._label("source"))
            return
        self._append(new)

    def _refuse(self, path: Path, code: str, alone: bool = True) -> None:
        """Name a file that is too large. Advise its tool only if that one accepts more."""
        if code != "too_large":
            self._bar.show_error(self._label(code))
            return
        # The signature check, Office conversions and PDF creation accept less than the batch.
        alone = alone and path.suffix.lower() == ".pdf"
        key = "batch_too_large" if alone else "batch_over_limit"
        self._bar.show_error(self._label(key, name=path.name))

    def _drop(self) -> None:
        i = self._list.currentRow()
        if 0 <= i < len(self._items):
            self._items.pop(i)
        self._refresh()

    def _empty(self) -> None:
        self._items.clear()
        self._refresh()

    def _detail(self, index: int) -> None:
        self._details.setPlainText(self._history[index] if 0 <= index < len(self._history) else "")

    def _refresh(self) -> None:
        self._bar.clear_result()
        self._list.clear()
        self._details.clear()
        self._history = []
        self._unfinished.clear()
        self._retry.hide()
        ready = self._prepared()
        self._add.setEnabled(bool(ready))
        self._add.setToolTip(self._name(ready[0]) if ready else self._label(self._unprepared))
        self._again.setEnabled(len(ready) == 1 and ready[0].reusable)
        self._remove.setEnabled(bool(self._items))
        self._clear.setEnabled(bool(self._items))
        self._header.setText(self._label("pending", count=len(self._items)))
        self._bar.set_blocker("" if self._items else self._label("batch_empty"))
        for n, entry in enumerate(self._items, 1):
            source = " + ".join(s.name for s in entry.sources)
            dest = entry.target or (
                entry.request.output_dir if isinstance(entry.request, JobRequest) else None
            )
            if isinstance(entry.request, Workflow):
                source += "\n" + " → ".join(
                    f"{index}. " + step_label(step, self._locale)
                    for index, step in enumerate(entry.request.steps, 1)
                )
            if isinstance(entry.request, OfficeRequest) and entry.request.kind == "excel":
                source += "\n" + (
                    self._label("batch_visible")
                    if entry.all_pages
                    else " · ".join(entry.sheet_names)
                )
                if entry.request.fit_width:
                    source += "\n" + tr("office.fit", self._locale)
            if isinstance(entry.request, JobRequest):
                options = entry.request.options
                if isinstance(options, InsertPagesOptions):
                    position = tr(
                        "insert.summary.after"
                        if options.insert_after_page
                        else "insert.summary.start",
                        self._locale,
                        page=options.insert_after_page,
                    )
                    pages = ", ".join(map(str, options.page_numbers))
                    source += "\n" + self._label(
                        "batch_insert_pages", pages=pages, position=position
                    )
                elif entry.at_end:
                    source += "\n" + tr("blank.position.end", self._locale)
                elif entry.all_pages:
                    source += "\n" + tr("rotation.target.all", self._locale)
            if entry.series_base:
                source += "\n" + self._label("batch_prefix", name=entry.series_base.name)
            if entry.split_size:
                source += "\n" + self._label("batch_every", size=entry.split_size)
            if entry.expected_fingerprint:
                source += (
                    "\n" + tr("cert.fingerprint", self._locale) + "\n" + entry.expected_fingerprint
                )
            self._history.append(source + ("\n→ " + str(dest) if dest else ""))
            self._list.addItem(
                QListWidgetItem(f"{n}. {self._name(entry)} · {entry.sources[0].name}")
            )
        self._list.setCurrentRow(len(self._items) - 1)

    def _start(self) -> None:
        if not self._items or self._thread:
            return
        # Only reviewed, non-secret jobs remain eligible for an explicit retry.
        # Keep the original stamps so a changed input can never be substituted.
        self._unfinished = {
            i: item for i, item in enumerate(self._items) if not item.secret and item.reusable
        }
        self._log = [self._label("skip")] * len(self._items)
        self._passed = 0
        for button in (
            self._add,
            self._again,
            self._remove,
            self._clear,
            self._choose,
            self._attachments,
            self._quick,
        ):
            button.setEnabled(False)
        self._bar.set_running()
        self._thread = BatchThread(self, tuple(self._items))
        self._thread.stepped.connect(self._step)
        self._thread.started_item.connect(self._running)
        self._thread.finished.connect(self._finished)
        self._thread.start()

    def _running(self, index: int) -> None:
        self._list.setCurrentRow(index)
        self._bar.set_progress(
            index + 1,
            len(self._items),
            self._label("batch_running", index=index + 1, count=len(self._items)),
        )

    def _step(self, index: int, result: JobResult | str | Plan) -> None:
        if isinstance(result, Plan):
            success = False
            text = tr(
                "compose." + result.issue,
                self._locale,
                index=result.index,
                count=result.counts[-1] if result.counts else 0,
            )
        elif isinstance(result, JobResult):
            request = self._items[index].request
            success = result.success
            text = (
                self._label("done")
                if success
                else job_result_message(
                    result,
                    self._locale,
                    "cert"
                    if isinstance(request, JobRequest)
                    and request.operation == OperationType.SIGN_PDF
                    else "share"
                    if self._items[index].tool in {"batch_clean", "share_check"}
                    else self._items[index].tool,
                )
            )
            if self._items[index].tool == "ocr_pdf" and success:
                text = quality_message(result, self._locale) or text
            if result.output_files:
                self._history[index] = "\n".join(
                    [
                        self._history[index].split("\n→")[0],
                        *("→ " + str(p) for p in result.output_files),
                    ]
                )
        elif result in {"match", "mismatch"}:
            success = result == "match"
            text = tr("cert." + result, self._locale)
        else:
            success = result in {"identical", "different", "intact"} or result.isdigit()
            text = self._label("count", number=result) if result.isdigit() else self._label(result)
        if success:
            self._unfinished.pop(index, None)
        self._passed += int(success)
        self._log[index] = text
        self._list.item(index).setText(
            f"{index + 1}. {text} · {self._items[index].sources[0].name}"
        )
        self._detail(index)

    def _finished(self) -> None:
        if not self._thread:
            return
        self._thread.deleteLater()
        self._thread = None
        count = len(self._items)
        for i, entry in enumerate(self._items):
            summary = self._name(entry) + " · " + self._log[i]
            self._history[i] = summary + "\n" + self._history[i]
            status = self._log[i] if i in self._unfinished else summary
            self._list.item(i).setText(f"{i + 1}. {status} · {entry.sources[0].name}")
        self._detail(self._list.currentRow())
        self._items.clear()
        self._header.setText(self._label("result"))
        self._bar.finish_inspection(
            self._label("batch_done", done=self._passed, count=count), success=self._passed == count
        )
        self._bar.set_blocker(self._label("batch_empty"))
        self._retry.setText(self._label("batch_retry") + f" ({len(self._unfinished)})")
        self._retry.setVisible(bool(self._unfinished))
        self._attachments.setEnabled(True)
        self._quick_changed()
        self._quick.setEnabled(True)
        self._clear.setEnabled(True)
        ready = self._prepared()
        self._add.setEnabled(bool(ready))
        self._again.setEnabled(len(ready) == 1 and ready[0].reusable)

    def _cancel(self) -> None:
        if self._thread:
            self._thread.executor.cancel()

    def reject(self) -> None:
        if self._thread:
            self._cancel()
            return
        self._items[:] = [entry for entry in self._items if not entry.secret]
        super().reject()
