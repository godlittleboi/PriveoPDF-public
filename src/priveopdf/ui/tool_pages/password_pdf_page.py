from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.jobs import (
    JobRequest,
    JobResult,
    OperationType,
    ProtectOptions,
    SignatureCheck,
    SignOptions,
    UnlockOptions,
    portable_pdf_password,
    validate_pdf_password,
)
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
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.form_tool_page import FormToolPageMixin
from priveopdf.ui.tool_pages.signature_placement import SignaturePlacement
from priveopdf.ui.tool_pages.viewer_tool_page import _identity
from priveopdf.workers.document_inspection_runner import QtDocumentInspectionRunner
from priveopdf.workers.job_runner import QtJobRunner


class PasswordPdfPage(FormToolPageMixin, QWidget):
    back_requested = Signal()
    visual_requested = Signal(object)
    workspace_files_added = Signal(list, bool)
    job_completed = Signal(object)
    output_pdf_requested = Signal(object)

    def __init__(
        self,
        operation: OperationType,
        locale: Locale = "en",
        settings: AppSettings | None = None,
        *,
        signatures: bool = False,
    ) -> None:
        super().__init__()
        self._locale = locale
        self._operation = operation
        self._signature_page = signatures
        self._protecting = operation is OperationType.PROTECT_PDF
        self._tool_key = "protect" if self._protecting else "unlock_pdf"
        self._settings = settings or AppSettings()
        self._input_path: Path | None = None
        self._replaced_input = False
        self._launch_context: ToolLaunchContext | None = None
        self._result: JobResult | None = None
        self._job_runner = QtJobRunner(self)
        self._job_runner.finished.connect(self._operation_finished)
        self._verifier = verifier = QtDocumentInspectionRunner(self, signature=True)
        verifier.finished.connect(self._verified)
        self.destroyed.connect(lambda: verifier.shutdown())
        self._verification: SignatureCheck | None = None
        self._cancelled = False
        self._source_identity: tuple[int, ...] = ()
        self._cert_identity: tuple[int, ...] = ()
        self._certificate: Path | None = None
        self._mode = QComboBox()
        self._mode.addItems(["", "", ""])
        self._mode.setVisible(self._protecting)
        self._profile = QComboBox()
        self._profile.addItems(["", ""])
        self._consent = QCheckBox()
        self._expected_label = QLabel()
        self._expected = QLineEdit()
        self._expected.setMaxLength(128)
        self._expected_label.setBuddy(self._expected)
        self._proofs = SecondaryButton()
        self._proofs.clicked.connect(self._show_proofs)
        self._choose_cert = SecondaryButton()
        self._choose_cert.clicked.connect(self._pick_certificate)
        self._cert_name = ElidedLabel()
        self._cert_name.setTextFormat(Qt.TextFormat.PlainText)
        self._cert_help = QLabel()
        self._cert_help.setWordWrap(True)
        self._cert_help.setObjectName("HelpText")
        self._description = QLabel()
        self._description.setObjectName("HelpText")
        self._description.setWordWrap(True)
        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._input = PdfInputPanel(multiple=False, locale=locale)
        self._input.paths_selected.connect(self._handle_files)
        self._document = ElidedLabel()
        # L4: the source is checked on load. Unlock reports a PDF that is not
        # protected before asking for any password.
        self._source_check = SourceCheck(locale, unlock_tool=not self._protecting)
        self._source_check.changed.connect(self._update_state)
        self._password_label = QLabel()
        self._password = QLineEdit()
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        self._password.setMaxLength(1024)
        self._password_label.setBuddy(self._password)
        self._confirm_label = QLabel()
        self._confirm = QLineEdit()
        self._confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self._confirm.setMaxLength(1024)
        self._confirm_label.setBuddy(self._confirm)
        self._no_print = QCheckBox()
        self._no_copy = QCheckBox()
        self._no_modify = QCheckBox()
        self._restrictions = (self._no_print, self._no_copy, self._no_modify)
        self._permission_help = QLabel()
        self._permission_help.setObjectName("HelpText")
        self._permission_help.setWordWrap(True)
        self._owner_label = QLabel()
        self._owner_confirm_label = QLabel()
        self._owner = QLineEdit()
        self._owner_confirm = QLineEdit()
        for label, field in (
            (self._owner_label, self._owner),
            (self._owner_confirm_label, self._owner_confirm),
        ):
            label.setBuddy(field)
            field.setEchoMode(QLineEdit.EchoMode.Password)
            field.setMaxLength(1024)
            field.textChanged.connect(self._update_state)
        self._show_owner = SecondaryButton()
        self._show_owner_confirm = SecondaryButton()
        self._show_password = SecondaryButton()
        self._show_confirm = SecondaryButton()
        for button, field in (
            (self._show_password, self._password),
            (self._show_confirm, self._confirm),
            (self._show_owner, self._owner),
            (self._show_owner_confirm, self._owner_confirm),
        ):
            button.setCheckable(True)
            button.toggled.connect(
                lambda shown, field=field, button=button: self._set_secret_visible(
                    field, button, shown
                )
            )
        self._password_help = QLabel()
        self._password_help.setObjectName("HelpText")
        self._password_help.setWordWrap(True)
        self._password.textChanged.connect(self._update_state)
        self._confirm.textChanged.connect(self._update_state)
        self._output = OutputTargetField(
            "file", locale, allow_replace=True, neutral_names=self._settings.neutral_output_names()
        )
        self._output.changed.connect(self._destination_changed)
        self._action_bar = ToolActionBar(locale)
        self._action_bar.set_action_text_key(f"password.{self._tool_key}.action")
        self._action_bar.action_requested.connect(self._start)
        self._action_bar.cancel_requested.connect(self._cancel)
        self._action_bar.open_pdf_requested.connect(self.output_pdf_requested.emit)
        panel = SurfacePanel(role="primary")
        controls = QVBoxLayout(panel)
        controls.setContentsMargins(*(SPACING["lg"],) * 4)
        controls.setSpacing(SPACING["md"])
        modes = QHBoxLayout()
        modes.addWidget(self._mode, 1)
        modes.addWidget(self._profile, 1)
        controls.addLayout(modes)
        self._visual = SecondaryButton()
        self._visual.setVisible(signatures)
        self._visual.clicked.connect(self._show_visual_editor)
        controls.addWidget(self._visual)
        controls.addWidget(self._cert_help)
        self._placement = SignaturePlacement(locale)
        self._placement.reset(None)
        self._placement.changed.connect(self._placement_changed)
        controls.addWidget(self._placement)
        controls.addWidget(self._expected_label)
        controls.addWidget(self._expected)
        controls.addWidget(self._proofs)
        bundle_row = QHBoxLayout()
        bundle_row.addWidget(self._choose_cert)
        bundle_row.addWidget(self._cert_name, 1)
        controls.addLayout(bundle_row)
        controls.addWidget(self._password_label)
        password_row = QHBoxLayout()
        password_row.addWidget(self._password, 1)
        password_row.addWidget(self._show_password)
        controls.addLayout(password_row)
        controls.addWidget(self._confirm_label)
        confirm_row = QHBoxLayout()
        confirm_row.addWidget(self._confirm, 1)
        confirm_row.addWidget(self._show_confirm)
        controls.addLayout(confirm_row)
        controls.addWidget(self._password_help)
        controls.addWidget(self._consent)
        permissions = QHBoxLayout()
        permissions.setSpacing(SPACING["md"])
        for checkbox in self._restrictions:
            checkbox.toggled.connect(self._permissions_changed)
            permissions.addWidget(checkbox)
        permissions.addStretch(1)
        controls.addLayout(permissions)
        self._owner_panel = QWidget()
        owner_layout = QVBoxLayout(self._owner_panel)
        owner_layout.setContentsMargins(0, 0, 0, 0)
        owner_layout.setSpacing(SPACING["sm"])
        owner_layout.addWidget(self._permission_help)
        owner_row = QHBoxLayout()
        for label, field, toggle in (
            (self._owner_label, self._owner, self._show_owner),
            (self._owner_confirm_label, self._owner_confirm, self._show_owner_confirm),
        ):
            column = QVBoxLayout()
            column.addWidget(label)
            row = QHBoxLayout()
            row.addWidget(field, 1)
            row.addWidget(toggle)
            column.addLayout(row)
            owner_row.addLayout(column, 1)
        owner_layout.addLayout(owner_row)
        controls.addWidget(self._owner_panel)
        controls.addWidget(self._output)
        controls.addWidget(self._action_bar)
        self._install_form_layout(panel)
        self._mode.currentIndexChanged.connect(self._mode_changed)
        self._profile.currentIndexChanged.connect(self._destination_changed)
        self._expected.textChanged.connect(self._destination_changed)
        self._consent.toggled.connect(self._consent_changed)
        self._password.textChanged.connect(self._password_typed)
        self.set_locale(locale)
        if signatures:
            self._mode.setCurrentIndex(1)
            view = self._mode.view()
            if isinstance(view, QListView):
                view.setRowHidden(0, True)

    def select_visible_signature(self, page_number: int = 1) -> None:
        """Select visible signing after the source is set, without reusing consent."""
        if not self._protecting or self._busy() or self._input_path is None:
            return
        self._mode.setCurrentIndex(1)
        self._clear_passwords()
        self._clear_certificate()
        self._placement.select(page_number)

    def _placement_changed(self) -> None:
        self._destination_changed()
        if self._placement.enabled_box.isChecked() and not self._placement.blocker():
            scroll = self.findChild(QScrollArea)
            if scroll:
                scroll.ensureWidgetVisible(self._placement, 0, SPACING["xxl"])

    def _consent_changed(self, accepted: bool) -> None:
        self._update_state()
        if accepted:
            scroll = self.findChild(QScrollArea)
            if scroll:
                scroll.ensureWidgetVisible(self._action_bar.action_button(), 0, SPACING["lg"])

    def _show_proofs(self) -> None:
        from priveopdf.ui.signature_proofs import ProofDialog

        if self._busy() or not self._verifying or not self._input_path or self._blocker():
            return
        dialog = ProofDialog(
            self,
            self._locale,
            self._input_path,
            self._source_identity,
            self.expected_fingerprint(),
        )
        dialog.open()

    def _show_visual_editor(self) -> None:
        if self._input_path is not None and self._visual.isEnabled():
            self._clear_passwords()
            self.visual_requested.emit(self._input_path)

    @property
    def _signing(self) -> bool:
        return self._protecting and self._mode.currentIndex() == 1

    @property
    def _verifying(self) -> bool:
        return self._protecting and self._mode.currentIndex() == 2

    def _lifting(self) -> bool:
        """Unlock a PDF that opens without password: only its owner password lifts the limits."""
        return not self._protecting and self._source_check.restricted()

    def _busy(self) -> bool:
        return self._job_runner.is_running() or self._verifier.is_running()

    def busy_document_paths(self) -> tuple[Path, ...]:
        return (self._input_path,) if self._busy() and self._input_path else ()

    def _mode_changed(self) -> None:
        self._placement.reset(self._input_path)
        self._clear_passwords()
        self._clear_certificate()
        self._reset_permissions()
        self._output.clear()
        self._output.set_replacement_allowed(not (self._signing or self._verifying))
        self._output.setVisible(not self._verifying)
        self._destination_changed()
        self._propose_output()
        self._mode_labels()

    def _mode_labels(self) -> None:
        key = f"password.{self._tool_key}.action"
        if self._signing or self._verifying:
            key = "cert.sign_action" if self._signing else "cert.verify_action"
        self._action_bar.set_action_text_key(key)
        self._cert_help.setText(
            tr("cert.sign_help" if self._signing else "extra.proof_intro", self._locale)
        )

    def _pick_certificate(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self, tr("cert.choose", self._locale), "", tr("cert.filter", self._locale)
        )
        if selected:
            self._set_certificate(Path(selected))

    def _clear_certificate(self) -> None:
        self._certificate = None
        self._cert_identity = ()
        self._cert_name.setText("")
        self._consent.setChecked(False)
        self._expected.setText("")

    def _set_certificate(self, path: Path) -> None:
        self._clear_passwords()
        self._certificate = path
        self._cert_identity = _identity(path)
        self._cert_name.setText(path.name)
        self._destination_changed()

    def _set_input(self, path: Path) -> None:
        if self._busy():
            return
        identity = _identity(path)
        if path == self._input_path and identity == self._source_identity:
            # L4: the same file may have changed (unlocked in place): check it again,
            # but never put a warning in place of the result that replaced it (L1).
            if self._result is None:
                self._source_check.check([path])
            return
        self._clear_passwords()
        self._reset_permissions()
        self._clear_certificate()
        self._verification = None
        self._source_identity = identity
        self._input_path = path
        self._placement.reset(path)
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
        if source is not None and not self._verifying:
            directory = proposed_output_directory(source, self._settings)
            suffix = output_suffix("sign_pdf" if self._signing else self._tool_key, self._locale)
            self._output.propose(
                directory, source.stem, suffix, source=None if self._signing else source
            )

    def _set_secret_visible(self, field: QLineEdit, button: SecondaryButton, shown: bool) -> None:
        field.setEchoMode(QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password)
        button.setText(tr("password.hide" if shown else "password.show", self._locale))
        button.setAccessibleName(
            tr("password.hide_accessible" if shown else "password.show_accessible", self._locale)
        )

    def _restricted(self) -> bool:
        return self._protecting and any(box.isChecked() for box in self._restrictions)

    def _reset_permissions(self) -> None:
        for checkbox in self._restrictions:
            checkbox.setChecked(False)

    def _permissions_changed(self) -> None:
        if not self._restricted():
            self._clear_owner()
        self._destination_changed()

    def _clear_owner(self) -> None:
        self._owner.setText("")
        self._owner_confirm.setText("")
        self._show_owner.setChecked(False)
        self._show_owner_confirm.setChecked(False)

    def _clear_passwords(self) -> None:
        # setText(""), not clear(): clear() is undoable, so Show then Ctrl+Z gave
        # the secret back (security finding S1); setText resets the undo history.
        self._password.setText("")
        self._confirm.setText("")
        self._show_password.setChecked(False)
        self._show_confirm.setChecked(False)
        self._clear_owner()

    def _password_typed(self) -> None:
        self._consent.setChecked(False)
        if self._replaced_input and self._result is not None and self._result.success:
            self._destination_changed()

    def _destination_changed(self) -> None:
        self._consent.setChecked(False)
        self._result = None
        self._verification = None
        self._action_bar.clear_result()
        if self._input_path is not None and self._source_check.is_stale(self._input_path):
            # The result of a replacement is gone: its file is now the source.
            self._source_check.check([self._input_path])
        self._update_state()

    def _build_job(self) -> JobRequest:
        output_path = self._output.path()
        if self._input_path is None or output_path is None:
            raise ValueError("password operation input or destination missing")
        if self._verifying:
            raise ValueError("verification is read-only")
        if self._signing:
            if self._certificate is None or not self._consent.isChecked():
                raise ValueError("certificate and consent required")
            visible_page, position = self._placement.selection()
            return JobRequest(
                OperationType.SIGN_PDF,
                (self._input_path, self._certificate),
                output_path.parent,
                SignOptions(
                    output_path,
                    self._source_identity,
                    self._cert_identity,
                    pades=self._profile.currentIndex() == 0,
                    visible_page=visible_page,
                    position=position,
                ),
                password=self._password.text(),
            )
        if self._protecting and self._password.text() != self._confirm.text():
            raise ValueError("password confirmation does not match")
        if self._restricted() and self._owner.text() != self._owner_confirm.text():
            raise ValueError("owner confirmation does not match")
        replacing = self._output.replacing()
        return JobRequest(
            self._operation,
            (self._input_path,),
            output_path.parent,
            ProtectOptions(
                output_path,
                replace_input=replacing,
                allow_print=not self._no_print.isChecked(),
                allow_copy=not self._no_copy.isChecked(),
                allow_modify=not self._no_modify.isChecked(),
            )
            if self._protecting
            else UnlockOptions(output_path, replace_input=replacing),
            password=self._password.text(),
            owner_password=self._owner.text() if self._restricted() else None,
        )

    def _cancel(self) -> None:
        if self._verifier.is_running():
            self._cancelled = True
            self._verifier.cancel()
        else:
            self._job_runner.cancel()

    def _verified(self, report: SignatureCheck) -> None:
        if self._cancelled:
            report = SignatureCheck("cancelled")
        elif self._input_path is None or _identity(self._input_path) != self._source_identity:
            report = SignatureCheck("unavailable")
        self._verification = report
        self._show_verification(report)
        self._update_state()

    def expected_fingerprint(self) -> str:
        return self._expected.text().strip().replace(":", "").replace(" ", "").lower()

    def _show_verification(self, report: SignatureCheck) -> None:
        success = report.status == "intact"
        lines = [tr("cert." + report.status, self._locale)]
        if report.fingerprint:
            expected = self.expected_fingerprint()
            if expected:
                matched = report.fingerprint == expected
                success = success and matched
                lines.insert(0, tr("cert.match" if matched else "cert.mismatch", self._locale))
            lines.extend(
                (
                    tr("cert.profile." + report.profile, self._locale) + " · " + report.algorithm,
                    tr("cert.dates", self._locale, start=report.valid_from, end=report.valid_until),
                    tr("cert.fingerprint", self._locale),
                    " ".join(report.fingerprint[i : i + 8] for i in range(0, 64, 8)),
                )
            )
        self._action_bar.finish_inspection("\n".join(lines), success=success)

    def _start(self) -> None:
        if self._busy() or self._input_path is None or self._blocker():
            self._update_state()
            return
        if self._verifying:
            self._verification = None
            self._cancelled = False
            self._verifier.start(self._input_path)
            self._action_bar.set_running(tr("cert.progress", self._locale))
            self._update_state()
            return
        if self._output.replacing():
            answer = QMessageBox.question(
                self,
                tr("password.replace_title", self._locale),
                tr(
                    "password.replace_confirmation",
                    self._locale,
                    name=self._input_path.name if self._input_path else "",
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._result = None
        self._replaced_input = self._output.replacing()
        self._job_runner.start(self._build_job())
        self._clear_passwords()
        if self._signing:
            self._clear_certificate()
        self._action_bar.set_running(
            tr("cert.sign_progress" if self._signing else "password.progress", self._locale)
        )
        self._update_state()

    def _operation_finished(self, result: JobResult) -> None:
        if result.success and not self._replaced_input:
            # Next free name first: a destination change clears the displayed result.
            self._output.refresh()
        if result.success and self._replaced_input and self._input_path is not None:
            self._source_identity = _identity(self._input_path)
        self._result = result
        self._password.setAccessibleName(self._password_label.text())
        self._confirm.setAccessibleName(self._confirm_label.text())
        self._action_bar.finish(result, self._result_message(result))
        if result.success:
            open_output_folder_if_requested(self._settings, result)
        self._update_state()
        # Keep the result visible; encrypted outputs are opened explicitly.
        self.job_completed.emit(result)

    def _result_message(self, result: JobResult) -> str:
        if self._signing:
            message = job_result_message(result, self._locale, "cert")
            if result.success:
                profile = self._profile.currentText()
                return message + "\n" + profile + " · " + tr("cert.signed", self._locale)
            return message
        if result.success:
            key = "password.protected" if self._protecting else "password.unlocked"
            if self._replaced_input:
                return tr(key + "_replaced", self._locale)
            return job_result_message(result, self._locale) + "\n" + tr(key, self._locale)
        if result.technical_detail == "dangerous_output" and self._replaced_input:
            return tr("password.error.replacement_refused", self._locale)
        return job_result_message(result, self._locale, "password")

    def _password_state(self) -> tuple[bool, bool]:
        valid_password = False
        if self._password.text():
            try:
                validate_pdf_password(self._password.text())
                valid_password = True
            except (TypeError, ValueError):
                pass
        matches = (
            self._signing or not self._protecting or self._password.text() == self._confirm.text()
        )
        return valid_password, matches

    def _blocker(self) -> str:
        valid_password, matches = self._password_state()
        if self._input_path is None:
            return tr("tool.required.source", self._locale)
        problem = self._source_check.blocker_text()
        if problem:
            return problem
        if self._verifying or self._signing:
            return self._certificate_blocker(valid_password)
        if not self._password.text():
            return tr("password.required", self._locale)
        if not valid_password:
            return tr("password.invalid", self._locale)
        if self._protecting and not portable_pdf_password(self._password.text()):
            return tr("password.not_portable", self._locale)
        if not matches:
            return tr("password.mismatch", self._locale)
        if self._restricted():
            owner = self._owner.text()
            if not owner:
                return tr("password.owner_required", self._locale)
            try:
                validate_pdf_password(owner)
            except (TypeError, ValueError):
                return tr("password.invalid", self._locale)
            if not portable_pdf_password(owner):
                return tr("password.not_portable", self._locale)
            if owner == self._password.text():
                return tr("password.owner_distinct", self._locale)
            if owner != self._owner_confirm.text():
                return tr("password.owner_mismatch", self._locale)
        if self._output.path() is None:
            return tr("tool.required.output", self._locale)
        return ""

    def _certificate_blocker(self, valid_password: bool) -> str:
        if (
            not self._input_path
            or not self._source_identity
            or _identity(self._input_path) != self._source_identity
        ):
            return tr("cert.changed", self._locale)
        if self._verifying:
            if self._expected.text().strip() and (
                len(self._expected.text()) == self._expected.maxLength()
                or not re.fullmatch(r"[0-9a-f]{64}", self.expected_fingerprint())
            ):
                return tr("cert.bad_fingerprint", self._locale)
            return ""
        if self._source_check.has_signature():
            return tr("cert.error.signature_already_signed", self._locale)
        if self._placement.blocker():
            return self._placement.blocker()
        if not self._certificate or self._certificate.suffix.lower() not in (".p12", ".pfx"):
            return tr("cert.required", self._locale)
        if not self._cert_identity or _identity(self._certificate) != self._cert_identity:
            return tr("cert.changed", self._locale)
        if not valid_password:
            return tr(
                "password.invalid" if self._password.text() else "password.required", self._locale
            )
        if not self._consent.isChecked():
            return tr("cert.consent_required", self._locale)
        return "" if self._output.path() else tr("tool.required.output", self._locale)

    def _update_state(self, *_args: object) -> None:
        busy = self._busy()
        for widget in (
            self._mode,
            self._profile,
            self._placement,
            self._consent,
            self._expected,
            self._choose_cert,
            self._input,
            self._password,
            self._confirm,
            self._output,
            self._show_password,
            self._show_confirm,
            self._owner_panel,
            *self._restrictions,
        ):
            widget.setEnabled(not busy)
        # L4: no password field for a PDF that cannot be processed; a password
        # typed before the problem appeared is not kept behind hidden fields.
        asks_password = not self._verifying and not self._source_check.problem()
        self._visual.setVisible(self._signature_page and not self._verifying)
        self._visual.setEnabled(self._input_path is not None and self._mode.isEnabled())
        self._profile.setVisible(self._signing)
        self._placement.setVisible(self._signing and asks_password)
        self._expected_label.setVisible(self._verifying)
        self._expected.setVisible(self._verifying)
        self._proofs.setVisible(self._verifying)
        self._proofs.setEnabled(self._verifying and not busy and not self._blocker())
        self._consent.setVisible(self._signing and asks_password)
        self._consent.setEnabled(
            not busy
            and not self._placement.blocker()
            and bool(self._certificate and self._password.text())
        )
        self._choose_cert.setVisible(self._signing and asks_password)
        self._cert_name.setVisible(self._signing and asks_password)
        self._cert_help.setVisible(self._signing or self._verifying)
        if not asks_password and any(
            field.text()
            for field in (self._password, self._confirm, self._owner, self._owner_confirm)
        ):
            self._clear_passwords()
        for checkbox in self._restrictions:
            checkbox.setVisible(self._protecting and not self._signing and asks_password)
        self._owner_panel.setVisible(self._restricted() and asks_password)
        for widget in (self._password_label, self._password, self._show_password):
            widget.setVisible(asks_password)
        self._password_help.setVisible(asks_password)
        self._show_confirm.setVisible(self._protecting and not self._signing and asks_password)
        self._confirm.setVisible(self._protecting and not self._signing and asks_password)
        self._confirm_label.setVisible(self._protecting and not self._signing and asks_password)
        valid_password, matches = self._password_state()
        label_key, help_key = (
            ("password.new", "password.help")
            if self._protecting
            else ("password.known", "password.help_known")
        )
        if self._signing:
            label_key, help_key = "cert.unlock_label", "cert.unlock_help"
        elif self._lifting():
            label_key, help_key = "password.owner", "password.help_restricted"
        self._password_label.setText(tr(label_key, self._locale))
        self._password.setAccessibleName(self._password_label.text())
        if self._password.text() and not valid_password:
            help_key = "password.invalid"
        elif (
            self._protecting
            and not self._signing
            and not portable_pdf_password(self._password.text())
        ):
            help_key = "password.not_portable"
        elif self._protecting and self._confirm.text() and not matches:
            help_key = "password.mismatch"
        self._password_help.setText(tr(help_key, self._locale))
        self._action_bar.set_blocker(self._blocker())

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        self._mode.setAccessibleName(tr("cert.mode", locale))
        for i, key in enumerate(("cert.encrypt_mode", "cert.sign_mode", "cert.verify_mode")):
            self._mode.setItemText(i, tr(key, locale))
        self._profile.setAccessibleName(tr("cert.profile", locale))
        self._profile.setItemText(0, tr("cert.pades", locale))
        self._profile.setItemText(1, tr("cert.cms", locale))
        self._placement.set_locale(locale)
        self._consent.setText(tr("cert.consent", locale))
        self._expected_label.setText(tr("cert.expected", locale))
        self._expected.setAccessibleName(self._expected_label.text())
        self._choose_cert.setText(tr("cert.choose", locale))
        self._proofs.setText(tr("extra.proof_open", locale))
        self._visual.setText(tr("cert.visual", locale))
        for widget, key in (
            (
                self._description,
                "tool.sign_pdf.description"
                if self._signature_page
                else f"tool.{self._tool_key}.description",
            ),
            (self._back, "button.back"),
            (self._password_label, "password.new" if self._protecting else "password.known"),
            (self._confirm_label, "password.confirm"),
            (self._no_print, "password.no_print"),
            (self._no_copy, "password.no_copy"),
            (self._no_modify, "password.no_modify"),
            (self._owner_label, "password.owner"),
            (self._owner_confirm_label, "password.owner_confirm"),
            (self._permission_help, "password.permissions_help"),
        ):
            widget.setText(tr(key, locale))
        for field, button in (
            (self._password, self._show_password),
            (self._confirm, self._show_confirm),
            (self._owner, self._show_owner),
            (self._owner_confirm, self._show_owner_confirm),
        ):
            self._set_secret_visible(field, button, button.isChecked())
        self._owner.setAccessibleName(self._owner_label.text())
        self._owner_confirm.setAccessibleName(self._owner_confirm_label.text())
        self._input.set_locale(locale)
        self._source_check.set_locale(locale)
        self._output.set_locale(locale)
        self._action_bar.set_locale(locale)
        self._mode_labels()
        self._propose_output()
        self._password.setAccessibleName(self._password_label.text())
        self._confirm.setAccessibleName(self._confirm_label.text())
        if self._verification is not None:
            self._show_verification(self._verification)
        elif self._result is not None:
            self._action_bar.finish(self._result, self._result_message(self._result))
        self._update_state()

    def hideEvent(self, event) -> None:
        self._placement.reset(self._input_path)
        self._clear_passwords()
        self._clear_certificate()
        if self._verifier.is_running():
            self._cancel()
        if self._verification is not None:
            self._destination_changed()
        self._reset_permissions()
        # Rule 5: returning to the tool never finds "Replace this PDF" still checked.
        self._output.reset_replace()
        super().hideEvent(event)
