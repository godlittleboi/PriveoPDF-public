"""Optional read-only signature evidence checks outside the batch workflow."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from priveopdf.ui.components import ElidedLabel, GhostButton, PrimaryButton, SecondaryButton
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.local_dialog import LocalThread
from priveopdf.workers.local_tasks import LocalError, Task, fingerprint, refusal


class ProofDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        source: Path,
        identity: tuple[int, ...],
        expected: str,
    ) -> None:
        super().__init__(parent)
        self._locale: Locale = locale
        self._source = source
        self._identity = identity
        self._expected = expected
        self._thread: LocalThread | None = None
        self._paths: dict[str, tuple[Path, ...]] = {}
        self._snapshots: dict[str, tuple[tuple[int, ...], ...]] = {}
        self._names: dict[str, ElidedLabel] = {}
        self._buttons: dict[str, SecondaryButton] = {}
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(self._label("open"))
        layout = QVBoxLayout(self)
        name = ElidedLabel()
        name.setObjectName("SectionTitle")
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setText(source.name)
        layout.addWidget(name)
        note = QLabel(self._label("help"))
        note.setObjectName("HelpText")
        note.setWordWrap(True)
        layout.addWidget(note)
        files = QGridLayout()
        for index, role in enumerate(("root", "identity", "tsa", "support")):
            button = SecondaryButton(self._label(role))
            button.setAutoDefault(False)
            button.clicked.connect(lambda _checked=False, key=role: self._choose(key))
            self._buttons[role] = button
            files.addWidget(button, index, 0)
            label = ElidedLabel()
            label.setTextFormat(Qt.TextFormat.PlainText)
            self._names[role] = label
            files.addWidget(label, index, 1)
        files.setColumnStretch(1, 1)
        layout.addLayout(files)
        self._report = QPlainTextEdit()
        self._report.setAccessibleName(tr("extra.result", locale))
        self._report.setReadOnly(True)
        self._report.setTabChangesFocus(True)
        layout.addWidget(self._report, 1)
        warning = QLabel(self._label("limits"))
        warning.setObjectName("HelpText")
        warning.setWordWrap(True)
        layout.addWidget(warning)
        actions = QHBoxLayout()
        self._clear = GhostButton(self._label("reset"))
        self._clear.clicked.connect(self._reset)
        self._run = PrimaryButton(self._label("verify"))
        self._run.clicked.connect(self._start)
        self._close = GhostButton()
        self._close.clicked.connect(self.reject)
        for item in (self._clear, self._run, self._close):
            item.setAutoDefault(False)
            actions.addWidget(item)
        layout.addLayout(actions)
        self.resize(790, 650)
        self._reset()

    def _label(self, key: str) -> str:
        return tr("extra.proof_" + key, self._locale)

    def _state(self) -> None:
        busy = self._thread is not None
        for button in self._buttons.values():
            button.setEnabled(not busy)
        self._clear.setEnabled(not busy and bool(self._paths))
        self._run.setEnabled(not busy and "root" in self._paths)
        self._close.setText(tr("button.cancel" if busy else "options.close", self._locale))

    def _reset(self) -> None:
        self._paths.clear()
        self._snapshots.clear()
        for role, label in self._names.items():
            label.setText(self._label("required" if role == "root" else "optional"))
        self._report.clear()
        self._state()

    def _choose(self, role: str) -> None:
        if role == "support":
            names, _ = QFileDialog.getOpenFileNames(
                self,
                self._label(role),
                "",
                "X.509, CRL, OCSP (*.cer *.crt *.pem *.der *.crl *.ocsp *.ors)",
            )
        else:
            name, _ = QFileDialog.getOpenFileName(
                self, self._label(role), "", "X.509 (*.cer *.crt *.pem *.der)"
            )
            names = [name] if name else []
        if not names:
            return
        try:
            paths = tuple(Path(f) for f in names)
            if len(paths) + sum(len(p) for r, p in self._paths.items() if r != role) > 8:
                raise LocalError("limit")
            current = tuple(fingerprint(f) for f in paths)
            if any(item[2] > 2 * 1024**2 for item in current):
                raise LocalError("limit")
        except (OSError, LocalError):
            self._reset()
            self._report.setPlainText(self._label("invalid"))
            return
        self._snapshots[role] = current
        self._paths[role] = paths
        self._names[role].setText(" · ".join(f.name for f in paths))
        self._report.clear()
        self._state()

    def _start(self) -> None:
        if self._thread or "root" not in self._paths:
            return
        try:
            roles = tuple(role for role, paths in self._paths.items() for _ in paths)
            keys = tuple(f for files in self._paths.values() for f in files)
            task = Task("proofs", self._source, keys, roles=roles)
            known = tuple(s for batch in self._snapshots.values() for s in batch)
            if task.identities != (self._identity, *known):
                raise LocalError("changed")
        except (LocalError, OSError) as exc:
            self._report.setPlainText(tr("extra." + refusal(exc), self._locale))
            return
        self._report.setPlainText(tr("job.running", self._locale))
        thread = self._thread = LocalThread(self, task)
        thread.finished.connect(self._finished)
        self._state()
        thread.start()

    def _finished(self) -> None:
        thread = self._thread
        if thread is None:
            return
        self._thread = None
        self._state()
        thread.deleteLater()
        if thread.stop.is_set():
            self._report.setPlainText(tr("extra.cancel", self._locale))
        elif thread.error:
            self._report.setPlainText(tr("extra." + thread.error, self._locale))
        else:
            self._report.setPlainText(self._describe(thread.data))

    def _describe(self, data: dict) -> str:
        identity = data["identity"]
        if self._expected:
            identity = (
                "match"
                if self._expected == data["signer"] and identity != "mismatch"
                else "mismatch"
            )
        stamp = self._label("timestamp_" + data["timestamp"])
        if data["utc"]:
            stamp += " · " + data["utc"] + " UTC"
        return "\n".join(
            (
                self._label("intact"),
                self._label("identity_" + identity),
                self._label("chain_" + data["chain"]),
                self._label("revocation_" + data["revocation"]),
                stamp,
                "",
                self._label("sha_signer"),
                data["signer"],
                self._label("sha_root"),
                data["anchor"],
            )
        )

    def reject(self) -> None:
        if self._thread:
            self._thread.stop.set()
        else:
            super().reject()
