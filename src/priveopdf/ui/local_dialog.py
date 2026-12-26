"""Per-document actions with explicit consent, isolated computation and local results."""

from __future__ import annotations

import os
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.jobs import JobResult
from priveopdf.ui.components import (
    ElidedLabel,
    GhostButton,
    OutputTargetField,
    PdfInputPanel,
    SecondaryButton,
    ToolActionBar,
)
from priveopdf.ui.components.page_thumbnails import pages_to_range_expression
from priveopdf.ui.components.tool_flow import proposed_output_directory
from priveopdf.ui.i18n import Locale, tr
from priveopdf.utils.secure_paths import atomic_write_no_replace
from priveopdf.workers.local_tasks import LocalError, Task, execute, parse_glossary, refusal


class LocalThread(QThread):
    progress = Signal(int, int)

    def __init__(self, parent: QWidget, task: Task):
        super().__init__(parent)
        self.task = task
        self.stop = threading.Event()
        self.error = ""
        self.data: dict = {}

    def run(self) -> None:
        try:
            self.data = execute(self.task, self.stop, self.progress.emit)
        except LocalError as exc:
            self.error = str(exc)
        except Exception:
            self.error = "failed"


class LocalDialog(QDialog):
    open_pdf_requested = Signal(object)
    continue_requested = Signal(object, str)

    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        settings: AppSettings,
        mode: str,
        source: Path | None,
        tools: list[tuple[str, str]],
    ) -> None:
        super().__init__(parent)
        self._locale: Locale = locale
        self._settings = settings
        self._mode = mode
        self.setWindowTitle(self._label(mode))
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._thread: LocalThread | None = None
        self._source: Path | None = None
        self._keys: tuple[Path, ...] = ()
        self._inspected: Task | None = None
        self._credentials: Task | None = None
        self._body = QWidget()
        flow = QVBoxLayout(self._body)
        self._input = PdfInputPanel(locale=locale, settings=settings)
        self._input.paths_selected.connect(self._selected)
        self._name = ElidedLabel()
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._name.setObjectName("SectionTitle")
        flow.addWidget(self._input)
        flow.addWidget(self._name)
        self._report = QPlainTextEdit()
        self._report.setReadOnly(True)
        self._report.setAccessibleName(self._label("result"))
        self._report.setTabChangesFocus(True)
        self._output = OutputTargetField(
            "file", locale, neutral_names=settings.neutral_output_names()
        )
        self._bar = ToolActionBar(locale)
        self._bar.set_continue_tools(tools)
        self._bar.action_requested.connect(self._start)
        self._bar.open_pdf_requested.connect(self._open)
        self._bar.continue_requested.connect(self._continue)
        self._bar.cancel_requested.connect(self._cancel)
        self._choice = QComboBox()
        self._choice.setAccessibleName(self.windowTitle())
        if mode == "privacy":
            self._privacy(flow)
        elif mode == "security":
            self._security(flow)
        else:
            self._ai(flow)
        self._choice.currentIndexChanged.connect(self._reset)
        if mode == "security":
            flow.addWidget(self._report, 1)
        flow.addWidget(self._output)
        self._output.changed.connect(self._state)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._body)
        layout = QVBoxLayout(self)
        layout.addWidget(scroll, 1)
        layout.addWidget(self._bar)
        close = GhostButton(tr("options.close", locale))
        close.clicked.connect(self.reject)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        self.resize(740, 640)
        for button in self.findChildren(SecondaryButton):
            button.setAutoDefault(False)
        if source:
            self._selected([source])
        else:
            self._reset()

    def _label(self, key: str, **parts: object) -> str:
        return tr("extra." + key, self._locale, **parts)

    def _note(self, flow: QVBoxLayout, key: str) -> None:
        note = QLabel(self._label(key))
        note.setWordWrap(True)
        note.setObjectName("HelpText")
        flow.addWidget(note)

    def _privacy(self, flow: QVBoxLayout) -> None:
        self._note(flow, "inspect")
        self._report.setMinimumHeight(self._report.fontMetrics().lineSpacing() * 9)
        flow.addWidget(self._report, 1)
        self._metadata = QCheckBox(self._label("metadata"))
        self._metadata.toggled.connect(self._state)
        flow.addWidget(self._metadata)
        self._note(flow, "remove")
        self._files = QListWidget()
        self._files.setAccessibleName(self._label("remove"))
        self._files.itemChanged.connect(self._state)
        flow.addWidget(self._files)
        line = QHBoxLayout()
        self._attach = SecondaryButton(self._label("attach"))
        self._attach.clicked.connect(self._select_attachment)
        self._attachment_name = ElidedLabel()
        self._attachment_name.setTextFormat(Qt.TextFormat.PlainText)
        self._extract = SecondaryButton(self._label("extract_file"))
        self._extract.clicked.connect(self._extract_file)
        self._files.currentRowChanged.connect(self._state)
        line.addWidget(self._attach)
        line.addWidget(self._attachment_name, 1)
        line.addWidget(self._extract)
        flow.addLayout(line)

    def _select_attachment(self) -> None:
        if self._keys:
            self._keys = ()
        else:
            path, _ = QFileDialog.getOpenFileName(
                self,
                self._label("attach"),
                "",
                "PDF, TXT, PNG, JPEG (*.pdf *.txt *.png *.jpg *.jpeg)",
            )
            if not path:
                return
            self._keys = (Path(path),)
        self._attachment_name.setText(self._keys[0].name if self._keys else "")
        self._state()

    def _extract_file(self) -> None:
        if not self._inspected or self._files.currentRow() < 0:
            return
        buttons = QMessageBox.StandardButton
        if (
            QMessageBox.question(
                self,
                self.windowTitle(),
                self._label("extract_note"),
                buttons.Yes | buttons.No,
                buttons.No,
            )
            != buttons.Yes
        ):
            return
        dest, _ = QFileDialog.getSaveFileName(
            self, self._label("extract_file"), "attachment.bin", "BIN (*.bin)"
        )
        if dest:
            self._submit(
                "attachment", Path(dest) if dest.lower().endswith(".bin") else Path(dest + ".bin")
            )

    def _security(self, flow: QVBoxLayout) -> None:
        self._choice.addItem(self._label("encrypt"), "encrypt")
        self._choice.addItem(self._label("decrypt"), "decrypt")
        flow.addWidget(self._choice)
        self._note(flow, "keys")
        self._pick = SecondaryButton()
        self._pick.clicked.connect(self._choose_keys)
        self._key_list = ElidedLabel()
        self._key_list.setTextFormat(Qt.TextFormat.PlainText)
        self._password = QLineEdit()
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        self._password.setPlaceholderText(self._label("secret"))
        self._password.setAccessibleName(self._label("secret"))
        self._password.setMaxLength(512)
        self._confirmed = QCheckBox(self._label("verified"))
        self._confirmed.toggled.connect(self._state)
        for w in (self._pick, self._key_list, self._password, self._confirmed):
            flow.addWidget(w)

    def _ai(self, flow: QVBoxLayout) -> None:
        self._note(flow, "local")
        self._choice.addItem(self._label("summarize"), "summarize")
        self._choice.addItem(self._label("translate"), "translate")
        self._language = QComboBox()
        self._language.setAccessibleName(self._label("language"))
        for code, name in zip(
            ("fr", "en", "es", "de", "it", "pt"),
            ("Français", "English", "Español", "Deutsch", "Italiano", "Português"),
            strict=True,
        ):
            self._language.addItem(name, code)
        self._language.setCurrentIndex(self._language.findData(self._locale))
        line = QHBoxLayout()
        for w in (self._choice, self._language):
            line.addWidget(w)
        flow.addLayout(line)
        line = QHBoxLayout()
        self._refine = QCheckBox(self._label("refine"))
        self._refine.toggled.connect(self._reset)
        line.addWidget(self._refine)
        self._glossary = QLineEdit()
        self._glossary_label = QLabel(self._label("glossary_title"))
        self._glossary_label.setBuddy(self._glossary)
        line.addWidget(self._glossary_label)
        self._glossary.setPlaceholderText(self._label("glossary"))
        self._glossary.setAccessibleName(self._label("glossary_title"))
        self._glossary.setToolTip(self._label("glossary_help"))
        self._glossary.setAccessibleDescription(self._label("glossary_help"))
        self._glossary.textChanged.connect(self._reset)
        line.addWidget(self._glossary, 1)
        flow.addLayout(line)
        line = QHBoxLayout()
        self._first = QSpinBox()
        self._last = QSpinBox()
        for number, key, minimum in ((self._first, "first", 1), (self._last, "last", 0)):
            number.setRange(minimum, 100000)
            number.setPrefix(self._label(key))
            number.setAccessibleName(self._label(key))
            number.valueChanged.connect(self._reset)
            line.addWidget(number)
        self._last.setSpecialValueText(self._label("end"))
        self._save = SecondaryButton(self._label("save"))
        self._save.clicked.connect(self._save_text)
        line.addWidget(self._save)
        flow.addLayout(line)
        self._language.currentIndexChanged.connect(self._reset)
        self._parts = QComboBox()
        self._parts.setAccessibleName(self._label("compare_parts"))
        self._parts.currentIndexChanged.connect(self._compare)
        line = QHBoxLayout()
        line.addWidget(self._parts, 1)
        self._next_issue = SecondaryButton(self._label("next_issue"))
        self._next_issue.clicked.connect(self._review_next)
        line.addWidget(self._next_issue)
        flow.addLayout(line)
        self._check_note = QLabel()
        self._check_note.setWordWrap(True)
        self._check_note.setObjectName("HelpText")
        flow.addWidget(self._check_note)
        self._original = QPlainTextEdit()
        self._original.setReadOnly(True)
        self._original.setAccessibleName(self._label("original"))
        self._original.setTabChangesFocus(True)
        comparison = QHBoxLayout()
        comparison.addWidget(self._original)
        comparison.addWidget(self._report)
        flow.addLayout(comparison, 1)

    def _clear_text(self) -> None:
        self._full_text = ""
        self._sections: list = []
        self._parts.clear()
        self._refine.setVisible(self._choice.currentData() == "translate")
        self._glossary_label.setVisible(self._choice.currentData() == "translate")
        self._glossary.setVisible(self._choice.currentData() == "translate")
        self._next_issue.hide()
        self._parts.hide()
        self._original.clear()
        self._original.hide()
        self._report.clear()
        self._check_note.hide()
        self._save.setEnabled(False)

    def _review_next(self) -> None:
        current = self._parts.currentIndex()
        for step in range(len(self._sections)):
            index = (current + step) % len(self._sections)
            if self._sections[index][-1]:
                self._parts.setCurrentIndex(index + 1)
                self._original.setFocus()
                break

    def _compare(self, index: int) -> None:
        if index < 0:
            return
        self._original.setVisible(index > 0)
        if not index:
            self._original.clear()
            self._report.setPlainText(self._full_text)
            flagged = sum(bool(section[-1]) for section in self._sections)
            note = (
                self._label("flagged", count=flagged) if flagged else self._label("compare_parts")
            )
        else:
            _, _, source, target, checks = self._sections[index - 1]
            self._original.setPlainText(source)
            self._report.setPlainText(target)
            note = self._label("original_result")
            for check in checks:
                note += " " + self._label("check_" + check)
        self._check_note.setText(note)
        self._check_note.show()

    def _show_text(self, data: dict) -> None:
        self._full_text = data["text"]
        self._sections = data["sections"]
        self._parts.addItem(self._label("full_result"))
        for number, (first, last, _, _, checks) in enumerate(self._sections, 1):
            pages = str(first) if first == last else f"{first}-{last}"
            marker = "!  " if checks else ""
            self._parts.addItem(marker + self._label("part", number=number, pages=pages))
        self._parts.show()
        self._next_issue.setVisible(any(section[-1] for section in self._sections))
        self._save.setEnabled(True)

    def _selected(self, paths: list[Path]) -> None:
        if not paths or self._thread:
            return
        self._source = paths[0]
        self._name.setText(paths[0].name)
        self._input.set_loaded(True)
        if self._mode == "ai":
            self._glossary.clear()
            self._first.setValue(1)
            self._last.setValue(0)
        self._reset()

    def _reset(self) -> None:
        self._inspected = None
        self._credentials = None
        self._keys = ()
        self._bar.clear_result()
        self._report.clear()
        if self._mode == "security":
            encrypt = self._choice.currentData() == "encrypt"
            self._pick.setText(self._label("recipients" if encrypt else "credentials"))
            self._key_list.clear()
            self._confirmed.setVisible(encrypt)
            self._confirmed.setChecked(False)
            self._password.clear()
            self._password.setVisible(not encrypt)
        elif self._mode == "privacy":
            self._files.clear()
            self._files.hide()
            self._report.hide()
            self._metadata.setChecked(False)
            self._attachment_name.setText("")
        else:
            self._clear_text()
        self._output.setVisible(self._mode != "ai")
        if self._source and self._mode != "ai":
            suffix = {"encrypt": "_encrypted", "decrypt": "_decrypted"}.get(
                self._choice.currentData(), "_clean"
            )
            self._output.propose(
                proposed_output_directory(self._source, self._settings), self._source.stem, suffix
            )
        self._state()

    def _choose_keys(self) -> None:
        encrypt = self._choice.currentData() == "encrypt"
        if encrypt:
            names, _ = QFileDialog.getOpenFileNames(
                self, self._label("recipients"), "", "X.509 (*.pem *.crt *.cer *.der)"
            )
        else:
            name, _ = QFileDialog.getOpenFileName(
                self, self._label("credentials"), "", "PKCS#12 (*.p12 *.pfx)"
            )
            names = [name] if name else []
        if names:
            self._keys = tuple(Path(n) for n in names)
            self._credentials = None
            self._confirmed.setChecked(False)
            self._password.clear()
            self._key_list.setText(" · ".join(p.name for p in self._keys))
            self._report.clear()
            self._bar.clear_result()
            self._state()
            if encrypt and self._source:
                self._submit("certificates")

    def _removed(self) -> tuple[int, ...]:
        return tuple(
            i
            for i in range(self._files.count())
            if self._files.item(i).checkState() == Qt.CheckState.Checked
        )

    def _state(self) -> None:
        key = self._choice.currentData()
        blocker = "" if self._source else self._label("select")
        if self._mode == "privacy":
            self._extract.setEnabled(bool(self._inspected) and self._files.currentRow() >= 0)
            self._attach.setEnabled(self._inspected is not None)
            self._attach.setText(self._label("detach" if self._keys else "attach"))
            changed = bool(self._removed()) or self._metadata.isChecked()
            key = "save_with" if self._keys else "clean" if changed and self._inspected else "audit"
        elif self._mode == "security":
            if not self._keys:
                blocker = blocker or self._pick.text()
            elif key == "encrypt" and not (self._credentials and self._confirmed.isChecked()):
                blocker = blocker or self._label("verified")
        elif self._mode == "ai":
            if self._last.value() and self._first.value() > self._last.value():
                blocker = blocker or self._label("pages")
            if key == "translate":
                try:
                    parse_glossary(self._glossary.text())
                except LocalError:
                    blocker = blocker or self._label("glossary_error")
        self._bar.set_action_text_key("extra." + key)
        self._bar.set_blocker(blocker)

    def _start(self) -> None:
        if self._mode == "privacy":
            if self._inspected and (self._metadata.isChecked() or self._removed() or self._keys):
                buttons = QMessageBox.StandardButton
                if (
                    QMessageBox.question(
                        self,
                        self.windowTitle(),
                        self._label("warning")
                        + ("\n+ " + self._keys[0].name if self._keys else ""),
                        buttons.Yes | buttons.No,
                        buttons.No,
                    )
                    == buttons.Yes
                ):
                    self._submit("privacy")
            else:
                self._submit("audit")
        else:
            self._submit(self._choice.currentData())

    def _submit(self, op: str, attachment_output: Path | None = None) -> None:
        if not self._source or self._thread is not None:
            return
        if self._mode == "ai":
            self._clear_text()
        writes = op in {"privacy", "encrypt", "decrypt"}
        try:
            dest = self._output.path() if writes else attachment_output
            # Path.exists raises in a folder out of reach: the task itself answers for it.
            if writes and (dest is None or os.path.lexists(dest)):
                raise LocalError("failed")
            task = Task(
                op,
                self._source,
                () if op == "attachment" else self._keys,
                self._password.text() if op == "decrypt" else "",
                dest,
                op == "privacy" and self._metadata.isChecked(),
                self._removed() if op == "privacy" else (),
                self._first.value()
                if self._mode == "ai"
                else self._files.currentRow()
                if op == "attachment"
                else 1,
                self._last.value() if self._mode == "ai" else 0,
                self._language.currentData() if self._mode == "ai" else "fr",
                refine=op == "translate" and self._refine.isChecked(),
                glossary=self._glossary.text() if op == "translate" else "",
            )
            if op in {"privacy", "attachment"} and (
                not self._inspected or self._inspected.identities != task.identities[:1]
            ):
                raise LocalError("changed")
            if op == "encrypt" and (
                not self._credentials or self._credentials.identities != task.identities
            ):
                raise LocalError("changed")
        except (LocalError, OSError, ValueError) as exc:
            self._bar.show_error(self._label(refusal(exc)))
            return
        finally:
            if op == "decrypt":
                self._password.clear()
        self._body.setEnabled(False)
        self._bar.set_running(tr("job.running", self._locale))
        self._thread = LocalThread(self, task)
        self._thread.progress.connect(self._progress)
        self._thread.finished.connect(self._finished)
        self._thread.start()

    def _progress(self, done: int, total: int) -> None:
        if self._thread and self.sender() is self._thread:
            self._bar.set_progress(done, total, self._label("processing"))

    def _finished(self) -> None:
        thread = self._thread
        if not thread:
            return
        self._thread = None
        thread.deleteLater()
        self._body.setEnabled(True)
        task = thread.task
        data = thread.data
        if thread.error:
            code = "cert_error" if task.op == "certificates" else thread.error
            self._bar.finish_inspection(self._label(code), success=False)
            self._state()
            return
        message = self._label("ready")
        if task.op in {"audit", "privacy"}:
            if task.op == "audit":
                self._files.clear()
                for name, linked in data["attachments"]:
                    row = QListWidgetItem(name + " · " + self._label("linked") if linked else name)
                    row.setCheckState(Qt.CheckState.Unchecked)
                    if linked:
                        row.setFlags(Qt.ItemFlag.NoItemFlags)
                    self._files.addItem(row)
                if self._files.count():
                    height = min(3, self._files.count()) * self._files.sizeHintForRow(0)
                    self._files.setMaximumHeight(height + 2 * self._files.frameWidth() + 8)
                self._files.setVisible(self._files.count() > 0)
                self._inspected = task
            text = self._label(
                "report",
                pages=data["pages"],
                xmp=data["xmp"],
                files=len(data["attachments"]),
                hidden=pages_to_range_expression(data["hidden"]) or self._label("none"),
            )
            if data["signals"]:
                text += "\n\n" + self._label("review_pages")
                for key, pages in sorted(data["signals"].items()):
                    text += f"\n• {self._label(key)} · {pages_to_range_expression(pages)}"
            if data["document"]:
                text += "\n\n" + self._label("review_document")
                text += "".join("\n• " + self._label(key) for key in data["document"])
            if task.op == "privacy":
                text = self._label("unchanged") + "\n" + text
            self._report.setPlainText(text)
            self._report.show()
        elif task.op == "certificates":
            self._credentials = task
            self._report.setPlainText(
                "\n\n".join(
                    f"{key.name}\n{value}"
                    for key, value in zip(task.keys, data["certs"], strict=True)
                )
            )
        elif self._mode == "ai":
            self._show_text(data)
            message = self._label("parts", count=data["parts"])
        if task.op == "attachment":
            self._report.appendPlainText(str(task.output))
            self._bar.finish_inspection(self._label("done"), success=True)
            self._state()
            return
        if task.output:
            self._output.refresh()
            if task.op == "encrypt":
                self._report.setPlainText(str(task.output))
                self._confirmed.setChecked(False)
                self._credentials = None
                self._keys = ()
                self._key_list.clear()
                self._bar.finish_inspection(self._label("done"), success=True)
            else:
                self._bar.finish(JobResult(True, (task.output,), (), "OK", ""), self._label("done"))
        else:
            self._bar.finish_inspection(message, success=True)
        self._state()

    def _save_text(self) -> None:
        name, _ = QFileDialog.getSaveFileName(self, self._label("save"), "", "TXT (*.txt)")
        if not name or not self._source:
            return
        path = Path(name)
        if path.suffix.lower() != ".txt":
            path = Path(name + ".txt")
        try:
            text = self._full_text.encode()

            def save(stream):
                stream.write(text)

            atomic_write_no_replace(path, save, (self._source,), required_suffix=".txt")
        except Exception:
            self._bar.show_error(self._label("failed"))
        else:
            self._bar.finish_inspection(self._label("done"), success=True)

    def _open(self, path: Path) -> None:
        self.accept()
        self.open_pdf_requested.emit(path)

    def _continue(self, path: Path, key: str) -> None:
        self.accept()
        self.continue_requested.emit(path, key)

    def _cancel(self) -> None:
        if self._thread:
            self._thread.stop.set()

    def reject(self) -> None:
        if self._thread:
            self._cancel()
            return
        super().reject()
