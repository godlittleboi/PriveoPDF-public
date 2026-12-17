from __future__ import annotations

from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QIcon
from PySide6.QtWidgets import QLabel, QMainWindow, QMessageBox, QProgressBar, QVBoxLayout, QWidget

from priveopdf.ui.components.cards import SurfacePanel


def announce(widget: QWidget, message: str) -> None:
    """Only notify an active assistive client about visible status changes."""
    if message and widget.isVisible() and QAccessible.isActive():
        QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(widget, message))


def show_info(parent: QWidget, title: str, message: str) -> None:
    dialog = QMessageBox(parent)
    dialog.setIcon(QMessageBox.Icon.Information)
    dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
    dialog.setWindowTitle(title)
    dialog.setText(message)
    _strip_standard_button_icons(dialog)
    dialog.exec()


def show_error(parent: QWidget, title: str, message: str, detail: str = "") -> None:
    dialog = QMessageBox(parent)
    dialog.setIcon(QMessageBox.Icon.Warning)
    dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
    dialog.setWindowTitle(title)
    dialog.setText(message)
    if detail:
        dialog.setDetailedText(detail)
    _strip_standard_button_icons(dialog)
    dialog.exec()


def show_status_message(parent: QWidget, message: str, timeout_ms: int = 5000) -> None:
    window = parent.window()
    if isinstance(window, QMainWindow):
        window.statusBar().showMessage(message, timeout_ms)
        announce(window.statusBar(), message)
        return
    show_info(parent, "Information", message)


def _strip_standard_button_icons(dialog: QMessageBox) -> None:
    empty_icon = QIcon()
    for button in dialog.buttons():
        button.setIcon(empty_icon)


class ProgressOverlay(SurfacePanel):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(role="info", parent=parent)
        self.setObjectName("ProgressOverlay")
        self.setVisible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        self._label = QLabel()
        self._label.setObjectName("SectionTitle")
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        layout.addWidget(self._label)
        layout.addWidget(self._progress)

    def show_message(self, message: str) -> None:
        self._label.setText(message)
        self._progress.setRange(0, 0)
        self.setVisible(True)

    def show_progress(self, message: str, done: int, total: int) -> None:
        self._label.setText(message)
        self._progress.setRange(0, total)
        self._progress.setValue(done)
        self.setVisible(True)

    def hide_overlay(self) -> None:
        self.setVisible(False)
