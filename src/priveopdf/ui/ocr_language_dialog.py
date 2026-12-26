"""« Ajouter une langue » for Recognize text: pick a language by name, copy the
command that installs its system model, see it appear.

The dialog lists every Tesseract language package known to PriveoPDF
(`priveopdf.domain.ocr_languages`) and greys the installed ones. PriveoPDF
connects to nothing and cannot open the system installer: its document sandbox
has no system bus. Once the command is copied, the model folder is watched: the
language is reported as installed as soon as its file exists.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from priveopdf.domain.jobs import OCR_TESSDATA
from priveopdf.domain.ocr_languages import OCR_LANGUAGE_NAMES, install_command, ocr_language_name
from priveopdf.ui.components.buttons import GhostButton, PrimaryButton
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING

_WATCH_INTERVAL_MS = 2000


class OcrLanguageDialog(QDialog):
    """Emits `installed` with the model code each time a chosen model appears."""

    installed = Signal(str)

    def __init__(
        self,
        locale: Locale,
        installed_codes: tuple[str, ...],
        *,
        tessdata: Path = OCR_TESSDATA,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._locale = locale
        self._tessdata = tessdata
        self._installed = set(installed_codes)
        self._pending: str | None = None
        self.setWindowTitle(tr("ocr.add.title", locale))
        self.setModal(True)
        self.resize(520, 560)

        self._search = QLineEdit()
        self._search.setObjectName("OcrLanguageSearch")
        self._search.setPlaceholderText(tr("ocr.add.search", locale))
        self._search.textChanged.connect(self._filter)
        self._list = QListWidget()
        self._list.setObjectName("OcrLanguageList")
        self._list.currentItemChanged.connect(lambda *_: self._update_state())
        self._list.itemDoubleClicked.connect(lambda _item: self._copy_command())
        for code in sorted(OCR_LANGUAGE_NAMES, key=lambda c: ocr_language_name(c, locale)):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, code)
            self._list.addItem(item)
        self._status = QLabel()
        self._status.setObjectName("HelpText")
        self._status.setWordWrap(True)
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._copy_button = PrimaryButton(tr("ocr.add.copy", locale))
        self._copy_button.setObjectName("OcrLanguageCopy")
        self._copy_button.clicked.connect(self._copy_command)
        close_button = GhostButton(tr("options.close", locale))
        close_button.clicked.connect(self.accept)

        intro = QLabel(tr("ocr.add.intro", locale))
        intro.setObjectName("HelpText")
        intro.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*(SPACING["lg"],) * 4)
        layout.setSpacing(SPACING["md"])
        layout.addWidget(intro)
        layout.addWidget(self._search)
        layout.addWidget(self._list, 1)
        layout.addWidget(self._status)
        buttons = QHBoxLayout()
        buttons.addWidget(self._copy_button)
        buttons.addStretch(1)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        self._watch = QTimer(self)
        self._watch.setInterval(_WATCH_INTERVAL_MS)
        self._watch.timeout.connect(self._check_pending)
        self._refresh_items()
        self._update_state()

    def done(self, result: int) -> None:  # noqa: N802 - Qt override
        self._watch.stop()
        self._pending = None
        super().done(result)

    # Selection -------------------------------------------------------------

    def selected_code(self) -> str | None:
        item = self._list.currentItem()
        return None if item is None else str(item.data(Qt.ItemDataRole.UserRole))

    def _refresh_items(self) -> None:
        for index in range(self._list.count()):
            item = self._list.item(index)
            code = str(item.data(Qt.ItemDataRole.UserRole))
            name = ocr_language_name(code, self._locale)
            if code in self._installed:
                item.setText(tr("ocr.add.item_installed", self._locale, name=name, code=code))
            else:
                item.setText(tr("ocr.add.item", self._locale, name=name, code=code))

    def _filter(self, text: str) -> None:
        needle = text.strip().casefold()
        for index in range(self._list.count()):
            item = self._list.item(index)
            item.setHidden(bool(needle) and needle not in item.text().casefold())

    def _update_state(self) -> None:
        code = self.selected_code()
        self._copy_button.setEnabled(code is not None and code not in self._installed)
        if code is None:
            self._status.setText(tr("ocr.add.choose", self._locale))
        elif code in self._installed:
            self._status.setText(
                tr("ocr.add.already", self._locale, name=ocr_language_name(code, self._locale))
            )
        elif self._pending == code:
            self._status.setText(tr("ocr.add.copied", self._locale, command=install_command(code)))
        else:
            self._status.setText(tr("ocr.add.manual", self._locale, command=install_command(code)))

    # Install ---------------------------------------------------------------

    def _copy_command(self) -> None:
        code = self.selected_code()
        if code is None or code in self._installed:
            return
        QApplication.clipboard().setText(install_command(code))
        self._pending = code
        self._watch.start()
        self._update_state()

    def _check_pending(self) -> None:
        code = self._pending
        if code is None:
            self._watch.stop()
            return
        if (self._tessdata / f"{code}.traineddata").is_file():
            self._pending = None
            self._watch.stop()
            self._installed.add(code)
            self._refresh_items()
            self._status.setText(
                tr("ocr.add.done", self._locale, name=ocr_language_name(code, self._locale))
            )
            self._copy_button.setEnabled(False)
            self.installed.emit(code)
