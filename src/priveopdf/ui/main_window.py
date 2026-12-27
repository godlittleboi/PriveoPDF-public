from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import cast

from PySide6.QtCore import QLibraryInfo, QMimeData, QObject, QRect, QSize, Qt, QTimer, QTranslator
from PySide6.QtGui import QCloseEvent, QDragEnterEvent, QDropEvent, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.app_info import get_display_version, get_runtime_display_name
from priveopdf.app.beta_diagnostics import (
    mark_diagnostic_notice_seen,
    pending_abnormal_diagnostic,
)
from priveopdf.app.beta_integration import load_integration_manifest
from priveopdf.app.editor_recovery import (
    EditorInput,
    InputTask,
    claim_folder,
    claim_input,
    folder_name,
    input_folder,
)
from priveopdf.app.settings import AppSettings, normalize_theme_preset
from priveopdf.app.update_checker import UpdateCheckResult
from priveopdf.domain.document_context import (
    DocumentContext,
    DocumentSourceKind,
    ToolLaunchContext,
    ToolLaunchSource,
)
from priveopdf.domain.errors import (
    EncryptedPdfError,
    InvalidPdfError,
    UnsupportedEncryptionError,
)
from priveopdf.domain.jobs import CREATE_DOCUMENT_SUFFIXES, JobResult, OperationType
from priveopdf.ui.about_dialog import AboutDialog
from priveopdf.ui.beta_integration_panel import BetaIntegrationPanel
from priveopdf.ui.branding import build_app_icon
from priveopdf.ui.community_page import CommunityPage
from priveopdf.ui.components import (
    NavigationEntry,
    OutputTargetField,
    PdfInputPanel,
    Sidebar,
    SourceCheck,
    ToolActionBar,
    TopBar,
    show_info,
    show_status_message,
)
from priveopdf.ui.components.chrome import install_region_navigation
from priveopdf.ui.controllers import (
    NavigationController,
    StartupCoordinator,
    UpdateController,
    WorkspaceController,
)
from priveopdf.ui.dashboard import Dashboard
from priveopdf.ui.document_workspace import DocumentWorkspace
from priveopdf.ui.first_run_dialog import FirstRunDialog
from priveopdf.ui.i18n import Locale, normalize_locale, tr
from priveopdf.ui.job_registry import BusyDocumentRegistry
from priveopdf.ui.options_dialog import OptionsDialog
from priveopdf.ui.page_contracts import (
    LocalizedPage,
    OperationPage,
    ToolLaunchPage,
    WorkspaceDocumentPage,
    WorkspaceDocumentsPage,
)
from priveopdf.ui.reader_copy_dialog import ReaderCopyDialog
from priveopdf.ui.theme import ThemeManager
from priveopdf.ui.tool_pages.compare_pdf_page import ComparePdfPage
from priveopdf.ui.tool_pages.compose_pdf_page import ComposePdfPage
from priveopdf.ui.tool_pages.compress_pdf_page import CompressPdfPage
from priveopdf.ui.tool_pages.convert_pdf_page import ConvertPdfPage
from priveopdf.ui.tool_pages.create_pdf_page import CreatePdfPage
from priveopdf.ui.tool_pages.edit_pdf_page import EditPdfPage
from priveopdf.ui.tool_pages.forms_pdf_page import FormsPdfPage
from priveopdf.ui.tool_pages.insert_blank_page import InsertBlankPage
from priveopdf.ui.tool_pages.insert_pdf_pages_page import InsertPdfPagesPage
from priveopdf.ui.tool_pages.merge_pdf_page import MergePdfPage
from priveopdf.ui.tool_pages.ocr_pdf_page import OcrPdfPage
from priveopdf.ui.tool_pages.office_pdf_page import OfficePdfPage
from priveopdf.ui.tool_pages.page_operation_page import PageOperationPage
from priveopdf.ui.tool_pages.password_pdf_page import PasswordPdfPage
from priveopdf.ui.tool_pages.redact_pdf_page import RedactPdfPage
from priveopdf.ui.tool_pages.rotate_pdf_page import RotatePdfPage
from priveopdf.ui.tool_pages.scanner_pdf_page import ScannerPdfPage
from priveopdf.ui.tool_pages.share_pdf_page import SharePdfPage
from priveopdf.ui.tool_pages.visual_page_operation_page import VisualPageOperationPage
from priveopdf.ui.tool_pages.watermark_pdf_page import WatermarkPdfPage
from priveopdf.ui.tool_specs import TOOL_SPECS, TOOL_SPECS_BY_KEY, ToolSpec
from priveopdf.ui.workspace_state import (
    MAX_DOCUMENTS_PER_WORKSPACE,
    MAX_WORKSPACES,
    WorkspaceDocument,
)
from priveopdf.workers import render_client
from priveopdf.workers.document_metadata_cache import local_file_fingerprint
from priveopdf.workers.job_runner import PageCountResult
from priveopdf.workers.thread_shutdown import SHUTDOWN_WAIT_MS

MIN_WINDOW_WIDTH = 1180
MIN_WINDOW_HEIGHT = 700
# A page count changes the open document's status only for a fault of the PDF
# itself (protected, unreadable), never for a worker or isolation failure.
_DOCUMENT_FAILURE_CODES = frozenset(
    {
        EncryptedPdfError.technical_code,
        InvalidPdfError.technical_code,
        UnsupportedEncryptionError.technical_code,
    }
)


_FILE_CONVERSIONS = {
    ".doc": "word_to_pdf",
    ".docx": "word_to_pdf",
    ".odt": "word_to_pdf",
    ".xls": "excel_to_pdf",
    ".xlsx": "excel_to_pdf",
    ".ods": "excel_to_pdf",
    ".ppt": "powerpoint_to_pdf",
    ".pptx": "powerpoint_to_pdf",
    ".odp": "powerpoint_to_pdf",
    ".htm": "html_to_pdf",
    ".html": "html_to_pdf",
}


class MainWindow(QMainWindow):
    def __init__(
        self,
        initial_files: Sequence[Path] = (),
        *,
        settings: AppSettings | None = None,
    ) -> None:
        super().__init__()
        self._settings = settings or AppSettings()
        self._pending_batch: list = []
        self._locale: Locale = self._settings.language()
        self._qt_translator = QTranslator(self)
        self._translate_standard_controls()
        self._integration_manifest = load_integration_manifest()
        window_title = get_runtime_display_name()
        if self._integration_manifest is not None:
            window_title = tr(
                "beta.integration.window_title",
                self._locale,
                count=len(self._integration_manifest.pull_requests),
            )
        self.setWindowTitle(window_title)
        self.setObjectName("AppShell")
        self.setAcceptDrops(True)
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        app_icon = build_app_icon()
        self.setWindowIcon(app_icon)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setWindowIcon(app_icon)
        self._apply_initial_window_geometry()
        self._theme_manager = ThemeManager(settings=self._settings)
        self._theme_manager.apply()
        self._workspace_controller = WorkspaceController(self._settings)
        self._restored_missing_paths = self._workspace_controller.restored_missing_paths
        self._store = self._workspace_controller.store
        self._is_closing = False

        self._stack = QStackedWidget()
        self._dashboard = Dashboard(self._locale, self._settings)
        self._community_page = CommunityPage(self._locale)
        self._document_workspace = DocumentWorkspace(
            self._locale,
            self._settings.pdf_opening_mode(),
            title_in_top_bar=True,
        )
        self._register_page_capabilities()
        self._pages = self._build_pages()
        for page in self._pages.values():
            self._stack.addWidget(page)

        self._sidebar = Sidebar(
            self._navigation_entries(),
            self._locale,
            get_display_version(self._locale),
            self._store.workspaces(),
            self._store.active_workspace_id(),
            self._store.documents(),
            self._store.selected_document_id(),
            self._settings.sidebar_collapsed(),
        )
        self._top_bar = TopBar()
        self._top_bar.set_locale(self._locale)
        self._top_bar.set_theme_preset(self._theme_manager.preset)
        self._top_bar.set_tool_specs(global_tool_switcher_specs())

        shell = QWidget()
        shell.setObjectName("AppShell")
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self._sidebar)

        content = QFrame()
        content.setObjectName("AppShell")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self._top_bar)
        content_layout.addWidget(self._stack, 1)
        shell_layout.addWidget(content, 1)
        self._integration_panel = (
            BetaIntegrationPanel(self._integration_manifest, self._locale)
            if self._integration_manifest is not None
            else None
        )
        if self._integration_panel is not None:
            shell_layout.addWidget(self._integration_panel)
        self.setCentralWidget(shell)
        install_region_navigation(self, self._sidebar, self._top_bar, self._stack)

        self._navigation_controller = NavigationController(
            stack=self._stack,
            sidebar=self._sidebar,
            top_bar=self._top_bar,
            pages=self._pages,
            tool_launch_pages=self._tool_launch_pages,
            store=self._store,
            sync_page=self._sync_page_workspace,
            page_title=self._page_title,
            reduce_motion=lambda: self._theme_manager.reduce_motion,
        )
        self._update_controller = UpdateController(
            parent=self,
            settings=self._settings,
            sidebar=self._sidebar,
            locale=lambda: self._locale,
            is_closing=lambda: self._is_closing,
        )
        self._update_runner = self._update_controller.runner
        self._startup_coordinator = StartupCoordinator(
            parent=self,
            settings=self._settings,
            selected_document_path=self._selected_document_path,
            show_dashboard=self._show_dashboard,
            open_initial_documents=self._open_initial_documents,
            show_invalid_message=lambda: show_status_message(
                self, tr("document.initial.invalid", self._locale)
            ),
            show_multiple_message=lambda: show_status_message(
                self, tr("document.initial.opened_first", self._locale)
            ),
            apply_initial_preferences=self._apply_initial_setup_preferences,
            refresh_updates=self._refresh_update_status,
            disable_updates=self._update_controller.set_disabled,
            is_closing=lambda: self._is_closing,
            first_run_dialog_factory=FirstRunDialog,
        )
        self._startup_timer = self._startup_coordinator.timer
        self._initial_classification_runner = self._startup_coordinator.classification_runner

        self._dashboard.tool_requested.connect(self._show_page)
        self._dashboard.workspace_files_added.connect(self._add_workspace_files)
        self._dashboard.recent_requested.connect(self._open_recent_pdf)
        self._sidebar.navigation_requested.connect(self._show_page)
        self._sidebar.community_requested.connect(lambda: self._show_page("community"))
        self._sidebar.options_requested.connect(self._open_options)
        self._sidebar.update_check_requested.connect(self._update_controller.request_manual_check)
        self._sidebar.sidebar_collapsed_changed.connect(self._set_sidebar_collapsed)
        self._sidebar.workspace_create_requested.connect(self._create_workspace)
        self._sidebar.workspace_requested.connect(self._activate_workspace)
        self._sidebar.workspace_rename_requested.connect(self._rename_workspace)
        self._sidebar.workspace_delete_requested.connect(self._delete_workspace)
        self._sidebar.workspace_document_requested.connect(self._activate_workspace_document)
        self._sidebar.workspace_document_remove_requested.connect(self._remove_workspace_document)
        self._sidebar.workspace_tool_requested.connect(self._show_workspace_tool)
        self._document_workspace.home_requested.connect(self._show_dashboard)
        self._document_workspace.copy_requested.connect(self._export_reader_copy)
        self._document_workspace.workspace_files_added.connect(self._add_workspace_files)
        self._community_page.home_requested.connect(self._show_dashboard)
        self._document_workspace.tool_requested.connect(self._show_document_tool)
        self._document_workspace.reading_mode_changed.connect(self._set_document_reading_mode)
        self._document_workspace.bookmark_feedback.connect(
            lambda message: show_status_message(self, message)
        )
        self._top_bar.about_requested.connect(self._open_about)
        self._top_bar.toggle_theme_requested.connect(self._toggle_theme)
        self._top_bar.tool_requested.connect(self._show_global_tool)
        self._top_bar.extra_requested.connect(self._show_extra)
        self._top_bar.annotate_requested.connect(self._annotate)
        self._theme_manager.theme_changed.connect(self._theme_preset_changed)
        self._tool_switcher_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self._tool_switcher_shortcut.activated.connect(self._top_bar.open_tools_menu)
        # Tool pages (mission EX, lot 5): Ctrl+Enter starts the action, Escape goes
        # back. Bound to the central stack so the sidebar's inline rename keeps Escape.
        self._tool_shortcuts: list[QShortcut] = []
        for sequence, handler in (
            ("Ctrl+Return", self._run_current_tool_action),
            ("Ctrl+Enter", self._run_current_tool_action),
            ("Escape", self._leave_current_tool),
        ):
            shortcut = QShortcut(QKeySequence(sequence), self._stack)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(handler)
            self._tool_shortcuts.append(shortcut)
        self._stack.currentChanged.connect(self._sync_editing_window)
        self._connect_tool_pages()
        self._startup_coordinator.start(initial_files)
        if not initial_files and self._settings.initial_setup_completed():
            self._resume_editing()
        if self._restored_missing_paths:
            show_status_message(
                self,
                tr(
                    "workspace.restore.missing",
                    self._locale,
                    count=len(self._restored_missing_paths),
                ),
            )
        if pending_abnormal_diagnostic() is not None:
            QTimer.singleShot(0, self._show_pending_diagnostic_notice)

    def _resume_editing(self) -> None:
        """Reopen the latest interrupted entry, except those of a window still running."""
        if self._resume_verified_pdf():
            return
        reference = self._settings.editor_input(claim_input)
        if reference:
            self._resume_screen = self._stack.currentWidget()
            InputTask(reference).start(self._input_ready)

    def _input_ready(self, task: InputTask, state: object) -> None:
        if (
            self._is_closing
            or self._stack.currentWidget() != self._resume_screen
            or not self._settings.editor_input(lambda value: value == task.target)
        ):
            return
        if isinstance(state, EditorInput) and isinstance(task.target, str):
            self._open_tool_on(state.source, "edit_pdf", source_kind="workspace")
            editor = self._stack.currentWidget()
            if isinstance(editor, EditPdfPage):
                editor.resume_input(state, task.target)
        else:
            reference = str(task.target)
            self._settings.set_editor_input("", reference)
            if folder := folder_name(reference):
                lost = tr("edit.auto.lost", self._locale, folder=folder)
                show_status_message(self, lost, 15000)
            self._resume_editing()

    def _resume_verified_pdf(self) -> bool:
        """Reopen the verified draft whose entry is gone, before any older work.

        Only one is remembered: the drafts of the older work would replace it.
        """
        draft = self._settings.editor_draft()
        if (
            draft is None
            or self._settings.editor_input(lambda value: input_folder(value) == draft[0].parent)
            or not claim_folder(draft[0].parent)
        ):
            return False
        path, identity, number = draft
        self._open_tool_on(path, "edit_pdf", source_kind="workspace")
        editor = self._stack.currentWidget()
        if isinstance(editor, EditPdfPage):
            if editor._loaded_identity == identity:
                editor.begin_annotation(number)
                show_status_message(self, tr("edit.auto.recovered", self._locale))
            self._settings.forget_editor_draft()
        return True

    def _show_pending_diagnostic_notice(self) -> None:
        session = pending_abnormal_diagnostic()
        if session is None:
            return
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(tr("diagnostic.previous_crash.title", self._locale))
        dialog.setText(tr("diagnostic.previous_crash.message", self._locale))
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.exec()
        mark_diagnostic_notice_seen(session)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if self._creation_drop(event.mimeData()) or _dropped_pdf_paths(event.mimeData()):
            event.acceptProposedAction()
            return
        event.ignore()

    def _creation_drop(self, data: QMimeData) -> list[Path]:
        if self._current_key() not in {"dashboard", "create_pdf", *_FILE_CONVERSIONS.values()}:
            return []
        urls = data.urls()
        if any(not url.isLocalFile() or url.host() for url in urls):
            return []
        paths = [Path(url.toLocalFile()) for url in urls]
        if len(paths) == 1:
            route = _FILE_CONVERSIONS.get(paths[0].suffix.lower())
            if route and self._current_key() in {"dashboard", route}:
                return paths
        if self._current_key() not in {"dashboard", "create_pdf"}:
            return []
        if paths and all(
            path.suffix.lower() in {".jpg", ".jpeg", ".png", *CREATE_DOCUMENT_SUFFIXES}
            for path in paths
        ):
            return paths
        return []

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        """PDFs dropped anywhere go to the current tool's source, else to open documents."""

        sources = self._creation_drop(event.mimeData())
        if sources:
            if self._current_key() == "dashboard":
                self._show_page(_FILE_CONVERSIONS.get(sources[0].suffix.lower(), "create_pdf"))
            page = self._stack.currentWidget()
            if isinstance(page, (CreatePdfPage, OfficePdfPage)):
                page.add_files(sources)
                event.acceptProposedAction()
            return
        paths = _dropped_pdf_paths(event.mimeData())
        if not paths:
            event.ignore()
            return
        event.acceptProposedAction()
        page = self._stack.currentWidget()
        if isinstance(page, OcrPdfPage):
            if not page.accept_paths(paths):
                event.ignore()
            return
        if isinstance(page, ComparePdfPage):
            page.accept_paths(paths)
            return
        panels = (
            page.findChildren(PdfInputPanel)
            if page is not None
            and not isinstance(page, (CreatePdfPage, OfficePdfPage))
            and page in self._tool_launch_pages.values()
            else []
        )
        if panels:
            panels[0].accept_paths(paths)
            return
        self._add_workspace_files(paths)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        current = self._stack.currentWidget()
        if isinstance(current, EditPdfPage) and not current.confirm_discard():
            event.ignore()
            return
        self._is_closing = True
        self._startup_coordinator.close()
        self._settings.set_window_geometry(self.saveGeometry())
        self._workspace_controller.close()
        self._stop_background_work()
        QApplication.removeTranslator(self._qt_translator)
        super().closeEvent(event)

    def _stop_background_work(self) -> None:
        """B22: Qt aborted Python when it destroyed a still-running QThread."""

        for child in self.findChildren(QObject):
            shutdown = getattr(child, "shutdown", None)
            if callable(shutdown):
                shutdown()
        pool = render_client._pool()
        pool.clear()
        pool.waitForDone(SHUTDOWN_WAIT_MS)

    def _apply_initial_window_geometry(self) -> None:
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen is not None else QRect(0, 0, 1366, 768)
        # UX contract E9: nothing is cut or overlapping down to 1180 x 700.
        minimum = QSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.setMinimumSize(minimum)
        saved_geometry = self._settings.window_geometry()
        if saved_geometry is not None and self.restoreGeometry(saved_geometry):
            return
        size = QSize(
            max(minimum.width(), int(available.width() * 0.88)),
            max(minimum.height(), int(available.height() * 0.88)),
        )
        size.setWidth(min(size.width(), available.width()))
        size.setHeight(min(size.height(), available.height()))
        self.resize(size)
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def _build_pages(self) -> _LazyPages:
        """Shell pages now; each tool page on its first opening (startup time)."""

        factories = {
            spec.route_key: (lambda spec=spec: build_tool_page(spec, self._locale, self._settings))
            for spec in sorted(TOOL_SPECS, key=lambda item: item.order)
            if has_tool_page(spec)
        }
        return _LazyPages(
            {
                "dashboard": self._dashboard,
                "community": self._community_page,
                "document": self._document_workspace,
            },
            factories,
            self._page_built,
        )

    def _page_built(self, key: str, page: QWidget) -> None:
        """A tool page created on demand joins every registry, as at startup."""

        self._stack.addWidget(page)
        self._register_page(key, page)
        self._connect_tool_page(page)
        spec = TOOL_SPECS_BY_KEY.get(key)
        if spec is not None and spec.operation is not None:
            operation = spec.operation

            def record_if_successful(result: JobResult) -> None:
                if result.success:
                    self._settings.record_operation(operation)

            cast(OperationPage, page).job_completed.connect(record_if_successful)
        for _key, bar in self._tool_action_bars(page):
            bar.continue_requested.connect(self._continue_with_result)
        self._refresh_continue_tools()

    def _register_page_capabilities(self) -> None:
        self._workspace_document_pages: dict[QWidget, WorkspaceDocumentPage] = {}
        # PDF of the shown tool that the full session could not take.
        self._unlisted_source: Path | None = None
        self._workspace_documents_pages: dict[QWidget, WorkspaceDocumentsPage] = {
            self._dashboard: cast(WorkspaceDocumentsPage, self._dashboard)
        }
        self._tool_launch_pages: dict[str, ToolLaunchPage] = {}
        self._busy_document_registry = BusyDocumentRegistry()

    def _register_page(self, key: str, page: QWidget) -> None:
        if isinstance(page, ComparePdfPage):
            self._tool_launch_pages[key] = page
        elif isinstance(page, (CreatePdfPage, OfficePdfPage, ScannerPdfPage)):
            self._tool_launch_pages[key] = page
            self._busy_document_registry.register(page)
        elif isinstance(page, MergePdfPage):
            self._workspace_documents_pages[page] = page
            self._tool_launch_pages[key] = page
            self._busy_document_registry.register(page)
        elif isinstance(
            page,
            (
                PageOperationPage,
                VisualPageOperationPage,
                RotatePdfPage,
                InsertPdfPagesPage,
                InsertBlankPage,
                CompressPdfPage,
                ConvertPdfPage,
                OcrPdfPage,
                EditPdfPage,
                RedactPdfPage,
                WatermarkPdfPage,
                PasswordPdfPage,
                FormsPdfPage,
                SharePdfPage,
            ),
        ):
            self._workspace_document_pages[page] = page
            self._tool_launch_pages[key] = page
            self._busy_document_registry.register(page)
            if isinstance(page, EditPdfPage):
                page.objects_requested.connect(self._show_objects)
                page.annotation_next.connect(self._annotation_next)
                # Queued: the page is still loading the original of the refused entry.
                page.resume_refused.connect(
                    self._resume_verified_pdf, Qt.ConnectionType.QueuedConnection
                )
            if isinstance(page, InsertPdfPagesPage):
                self._workspace_documents_pages[page] = page

    def _connect_tool_pages(self) -> None:
        self._document_workspace.document_opened.connect(self._settings.record_recent_pdf)
        self._document_workspace.page_count_ready.connect(self._workspace_page_count_ready)
        self._document_workspace.page_count_failed.connect(self._workspace_page_count_failed)

    def _connect_tool_page(self, page: QWidget) -> None:
        if isinstance(
            page,
            (
                CompressPdfPage,
                ConvertPdfPage,
                OcrPdfPage,
                EditPdfPage,
                RedactPdfPage,
                WatermarkPdfPage,
                PasswordPdfPage,
                FormsPdfPage,
                SharePdfPage,
            ),
        ):
            page.back_requested.connect(self._handle_tool_back_requested)
            if isinstance(page, (EditPdfPage, FormsPdfPage, RedactPdfPage, WatermarkPdfPage)):
                page.page_count_ready.connect(self._workspace_page_count_ready)
                page.page_count_failed.connect(self._workspace_page_count_failed)
            page.workspace_files_added.connect(self._add_workspace_files)
            page.output_pdf_requested.connect(self._open_generated_pdf)
            if isinstance(page, (PasswordPdfPage, SharePdfPage)):
                page.job_completed.connect(self._password_job_finished)
            if isinstance(page, PasswordPdfPage):
                page.visual_requested.connect(self._visual_signature)
        elif isinstance(page, ComparePdfPage):
            page.back_requested.connect(self._handle_tool_back_requested)
        elif isinstance(page, (CreatePdfPage, OfficePdfPage, ScannerPdfPage)):
            page.back_requested.connect(self._handle_tool_back_requested)
            page.output_pdf_requested.connect(self._open_generated_pdf)
        elif isinstance(page, MergePdfPage):
            page.back_requested.connect(self._handle_tool_back_requested)
            page.workspace_files_added.connect(self._add_workspace_files)
            page.output_pdf_requested.connect(self._open_generated_pdf)
        elif isinstance(
            page,
            (
                PageOperationPage,
                VisualPageOperationPage,
                RotatePdfPage,
                InsertPdfPagesPage,
                InsertBlankPage,
            ),
        ):
            page.back_requested.connect(self._handle_tool_back_requested)
            page.workspace_files_added.connect(self._add_workspace_files)
            page.page_count_ready.connect(self._workspace_page_count_ready)
            page.page_count_failed.connect(self._workspace_page_count_failed)
            page.output_pdf_requested.connect(self._open_generated_pdf)
        for check in page.findChildren(SourceCheck):
            check.unlock_requested.connect(self._unlock_source)
            check.checked.connect(self._source_checked)

    def _visual_signature(self, path: Path) -> None:
        self._open_tool_on(path, "edit_pdf")
        page = self._stack.currentWidget()
        if isinstance(page, EditPdfPage):
            page.draw_signature()

    def _tool_action_bars(self, only: QWidget | None = None) -> list[tuple[str, ToolActionBar]]:
        return [
            (key, bar)
            for key, page in self._pages.items()
            if page in self._tool_launch_pages.values() and (only is None or page is only)
            for bar in page.findChildren(ToolActionBar)
        ]

    def _export_reader_copy(
        self, source: Path, identity: tuple[int, ...], pages: int, bookmarks: tuple[int, ...] = ()
    ) -> None:
        dialog = ReaderCopyDialog(
            self,
            self._locale,
            self._settings,
            source,
            identity,
            pages,
            self._continue_entries(),
            bookmarks,
        )
        dialog.open_pdf_requested.connect(self._open_generated_pdf)
        dialog.continue_requested.connect(self._continue_with_result)
        dialog.open()

    def _continue_entries(self) -> list[tuple[str, str]]:
        return [
            (spec.key, tr(spec.title_key, self._locale).upper())
            for spec in global_tool_switcher_specs()
            if spec.key != "view"
            and spec.key in self._pages
            and spec.input_kind in {"pdf_single", "pdf_multiple"}
        ]

    def _refresh_continue_tools(self) -> None:
        """L2: every tool but the current one and the viewer, in home order."""

        entries = self._continue_entries()
        for key, bar in self._tool_action_bars():
            bar.set_continue_tools([entry for entry in entries if entry[0] != key])

    def _continue_with_result(self, path: object, key: str) -> None:
        """L2: the produced PDF joins the open documents, then opens in `key`."""

        output_path = path if isinstance(path, Path) else Path(str(path))
        self._open_tool_on(output_path, key, source_kind="generated", last_output_path=output_path)

    def _unlock_source(self, path: object) -> None:
        """L4: `Unlock PDF` under a protected source opens Unlock on that file."""

        source = path if isinstance(path, Path) else Path(str(path))
        self._open_tool_on(source, "unlock_pdf")

    def _active_document(self, path: Path) -> WorkspaceDocument | None:
        """The document of `path` in the active session, the only one selectable."""

        resolved = path.resolve(strict=False)
        documents = self._store.documents()
        return next((item for item in documents if item.resolved_path == resolved), None)

    def _open_tool_on(
        self,
        path: Path,
        key: str,
        *,
        source_kind: DocumentSourceKind | None = None,
        last_output_path: Path | None = None,
    ) -> None:
        """Select `path` in the open documents, added if needed, then open `key`."""

        if path.suffix.lower() != ".pdf" or key not in self._pages:
            return
        if source_kind is not None or self._active_document(path) is None:
            self._add_documents_to_workspace(
                [path],
                source_kind=source_kind or "drop",
                last_output_path=last_output_path,
            )
        document = self._active_document(path)
        if document is None or not self._store.select_document(document.document_id):
            self._tell_not_added([path])
            return
        self._autosave_workspace_session()
        # The target tool opens before the views refresh: refreshing while the
        # source tool is shown would move it onto the new selection (Insert lost
        # its main PDF, independent review of PR 380).
        self._show_document_tool(key)
        self._refresh_workspace_views()

    def _source_checked(self, result: object) -> None:
        """L4: a check run by a tool also marks the open document ([protected])."""

        if not isinstance(result, PageCountResult):
            return
        if result.success:
            self._workspace_page_count_ready(result.pdf_path, result.page_count)
        else:
            self._workspace_page_count_failed(result.pdf_path, result.technical_detail)

    def _show_page(
        self,
        key: str,
        launch_context: ToolLaunchContext | None = None,
    ) -> None:
        if key not in {"view", "document"} and self._document_workspace.reading_mode():
            self._document_workspace.set_reading_mode(False)
        if key == "view":
            self._open_document_workspace()
            return
        self._unlisted_source = None
        if key == "merge" and launch_context is None:
            # L5 from Home too: Merge must know which open documents stay out.
            launch_context = self._build_tool_launch_context(
                key, source="dashboard", return_to_document=False
            )
        self._navigation_controller.show(key, launch_context)

    @property
    def _active_tool_launch_context(self) -> ToolLaunchContext | None:
        return self._navigation_controller.active_tool_launch_context

    @_active_tool_launch_context.setter
    def _active_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        self._navigation_controller.active_tool_launch_context = context

    def _show_dashboard(self) -> None:
        self._show_page("dashboard")

    def _current_tool_page(self) -> QWidget | None:
        page = self._stack.currentWidget()
        return page if page in self._pages.values() else None

    def _run_current_tool_action(self) -> None:
        page = self._current_tool_page()
        bars = page.findChildren(ToolActionBar) if page is not None else []
        if len(bars) == 1:
            # Same path as a click: nothing happens while the action is blocked.
            bars[0].request_action()

    def _leave_current_tool(self) -> None:
        # Escape leaves the reading mode first, like Ctrl+Shift+R, and stays on
        # the document; a second Escape goes back as usual.
        if (
            self._stack.currentWidget() is self._document_workspace
            and self._document_workspace.reading_mode()
        ):
            self._document_workspace.set_reading_mode(False)
            return
        if self._current_tool_page() is not None:
            self._handle_tool_back_requested()

    def _handle_tool_back_requested(self) -> None:
        current = self._stack.currentWidget()
        if isinstance(current, EditPdfPage) and not current.confirm_discard():
            return
        context = self._active_tool_launch_context
        if (
            context is not None
            and context.return_to_document
            and self._store.selected_document() is not None
        ):
            self._open_document_workspace()
            return
        self._show_dashboard()

    def _show_workspace_tool(self, key: str) -> None:
        if key == "view":
            self._open_document_workspace()
            return
        context = self._build_tool_launch_context(
            key,
            source="workspace_sidebar",
            return_to_document=False,
        )
        self._show_page(key, context)

    def _show_document_tool(self, key: str) -> None:
        if key == "view":
            self._open_document_workspace()
            return
        context = self._build_tool_launch_context(
            key,
            source="document_workspace",
            return_to_document=True,
        )
        self._show_page(key, context)

    def _annotate(self) -> None:
        number = 0
        if self._current_key() == "document":
            number = self._document_workspace.current_page_index()
        self._show_global_tool("edit_pdf")
        editor = self._stack.currentWidget()
        if isinstance(editor, EditPdfPage):
            editor.begin_annotation(number)

    def _annotation_next(self, path: Path, page: int, action: str) -> None:
        if action == "certificate":
            if self._active_document(path) is None:
                self._continue_with_result(path, "sign_pdf")
            else:
                self._open_tool_on(path, "sign_pdf")
            signing = self._stack.currentWidget()
            if isinstance(signing, PasswordPdfPage):
                signing.select_visible_signature(page)
        else:
            self._show_objects(path, page, remove=action == "delete_object")

    def _show_objects(self, source: Path | None, page: int, *, remove: bool = False) -> None:
        from priveopdf.ui.object_dialog import ObjectDialog

        dialog = ObjectDialog(
            self, self._locale, self._settings, source, self._continue_entries(), page
        )
        if remove:
            dialog.select_removal()
        dialog.open_pdf_requested.connect(self._open_generated_pdf)
        dialog.continue_requested.connect(self._continue_with_result)
        dialog.open()

    def _show_extra(self, key: str) -> None:
        from priveopdf.ui.local_dialog import LocalDialog

        if key == "objects":
            page = self._current_tool_page()
            if isinstance(page, EditPdfPage):
                page.request_objects()
            else:
                self._show_objects(self._selected_document_path(), 1)
            return
        if key == "queue":
            from priveopdf.ui.batch_dialog import BatchDialog

            batch = BatchDialog(
                self,
                self._locale,
                self._settings,
                self._pending_batch,
                self._current_key(),
                self._current_tool_page(),
                self._selected_document_path(),
            )
            batch.open()
            return
        dialog = LocalDialog(
            self,
            self._locale,
            self._settings,
            key,
            self._selected_document_path(),
            self._continue_entries(),
        )
        dialog.open_pdf_requested.connect(self._open_generated_pdf)
        dialog.continue_requested.connect(self._continue_with_result)
        dialog.open()

    def _show_global_tool(self, key: str) -> None:
        if key == "dashboard":
            self._show_dashboard()
            return
        if self._store.selected_document() is None:
            self._show_page(key)
            return
        if key == "merge" and len(self._store.documents()) >= 2:
            self._show_workspace_tool(key)
            return
        self._show_document_tool(key)

    def _toggle_theme(self) -> None:
        self._theme_manager.toggle_brightness()
        self._sync_store_preferences()

    def _theme_preset_changed(self, preset: str) -> None:
        self._top_bar.set_theme_preset(preset)
        self._sync_store_preferences()

    def _open_options(self) -> None:
        previous_locale = self._settings.language()
        dialog = OptionsDialog(self._settings, self._locale, self)
        dialog.preferences_changed.connect(self._apply_preferences)
        dialog.manual_update_check_requested.connect(
            lambda: self._start_manual_update_check(dialog)
        )
        dialog.release_page_requested.connect(self._update_controller.open_release_page)
        result = dialog.exec()
        self._dashboard.refresh_history_controls()
        language_changed = self._settings.language() != previous_locale
        if result == QDialog.DialogCode.Accepted and language_changed:
            show_info(
                self,
                tr("options.restart_required.title", self._locale),
                tr("options.restart_required.message", self._locale),
            )

    def _open_about(self) -> None:
        dialog = AboutDialog(self._locale, self._update_status_text(), self)
        dialog.exec()

    def _set_sidebar_collapsed(self, collapsed: bool) -> None:
        self._settings.set_sidebar_collapsed(collapsed)
        self._settings.sync()

    def _sync_editing_window(self, _index: int) -> None:
        editing = isinstance(self._stack.currentWidget(), EditPdfPage)
        # While editing, Ctrl+K inserts a link instead of opening the tool picker.
        self._tool_switcher_shortcut.setEnabled(not editing)
        self._set_document_reading_mode(self._document_workspace.reading_mode())

    def _set_document_reading_mode(self, enabled: bool) -> None:
        reading_document = enabled and self._stack.currentWidget() is self._document_workspace
        show_shell = not reading_document and not isinstance(
            self._stack.currentWidget(), EditPdfPage
        )
        self._sidebar.setVisible(show_shell)
        self._top_bar.setVisible(show_shell)

    def _activate_workspace_document(self, document_id: str) -> None:
        if self._store.select_document(document_id):
            self._autosave_workspace_session()
            self._open_document_workspace()

    def _create_workspace(self) -> None:
        workspace = self._store.add_workspace()
        if workspace is None:
            show_status_message(
                self,
                tr("workspace.limit_reached", self._locale, max_count=MAX_WORKSPACES),
            )
            return
        self._refresh_workspace_views()
        self._autosave_workspace_session()

    def _activate_workspace(self, workspace_id: str) -> None:
        if self._store.select_workspace(workspace_id):
            self._refresh_workspace_views()
            self._autosave_workspace_session()

    def _rename_workspace(self, workspace_id: str, name: str) -> None:
        if self._store.rename_workspace(workspace_id, name):
            self._refresh_workspace_views()
            self._autosave_workspace_session()

    def _delete_workspace(self, workspace_id: str) -> None:
        workspace = next(
            (
                candidate
                for candidate in self._store.workspaces()
                if candidate.workspace_id == workspace_id
            ),
            None,
        )
        if workspace is None:
            return
        if len(self._store.workspaces()) <= 1:
            show_info(
                self,
                tr("workspace.delete.last.title", self._locale),
                tr("workspace.delete.last.message", self._locale),
            )
            return
        if workspace.documents and not self._confirm_workspace_delete(workspace.name):
            return
        removed = self._store.remove_workspace(workspace_id)
        if removed is None:
            return
        for document in removed.documents:
            self._document_workspace.forget_bookmarks(document.document_id)
        self._refresh_workspace_views()
        self._autosave_workspace_session()
        show_status_message(self, tr("workspace.deleted", self._locale))

    def _confirm_workspace_delete(self, workspace_name: str) -> bool:
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(tr("workspace.delete.confirm.title", self._locale))
        dialog.setText(tr("workspace.delete.confirm.message", self._locale, name=workspace_name))
        delete_button = dialog.addButton(
            tr("workspace.delete", self._locale),
            QMessageBox.ButtonRole.AcceptRole,
        )
        dialog.addButton(tr("options.close", self._locale), QMessageBox.ButtonRole.RejectRole)
        self._strip_message_box_button_icons(dialog)
        dialog.exec()
        return dialog.clickedButton() is delete_button

    def _remove_workspace_document(self, document_id: str) -> None:
        document = self._store.document_by_id(document_id)
        if document is None:
            return
        if self._workspace_document_is_busy(document.path):
            show_info(
                self,
                tr("workspace.remove.busy.title", self._locale),
                tr("workspace.remove.busy.message", self._locale),
            )
            return
        removed = self._store.remove_document(document_id)
        if removed is None:
            return
        self._document_workspace.forget_bookmarks(document_id)
        self._refresh_workspace_views()
        self._autosave_workspace_session()
        show_status_message(self, tr("workspace.removed", self._locale))

    def _left_out(self, paths: Sequence[Path]) -> list[Path]:
        """The PDFs missing from the active session: it is full, or they are out of reach."""

        return [
            path
            for path in map(Path, paths)
            if path.suffix.lower() == ".pdf" and self._active_document(path) is None
        ]

    def _refused_when_full(self, paths: Sequence[Path]) -> list[Path]:
        """The PDFs left out of the active session because it holds its maximum."""

        if len(self._store.documents()) < MAX_DOCUMENTS_PER_WORKSPACE:
            return []
        return [path for path in self._left_out(paths) if local_file_fingerprint(path)]

    def _tell_not_added(self, paths: Sequence[Path]) -> None:
        refused = self._refused_when_full(paths)
        if refused:
            text = tr(
                "workspace.full",
                self._locale,
                limit=MAX_DOCUMENTS_PER_WORKSPACE,
                count=len(refused),
            )
        else:
            text = tr("workspace.document_not_added", self._locale)
        show_status_message(self, text)

    def _add_workspace_files(self, paths: list[Path], select_added: bool = True) -> None:
        added = self._add_documents_to_workspace(paths, source_kind="drop")
        if select_added:
            # E2 (#490): a tool works on the first file chosen, even one already open;
            # selecting only new documents sent the previous selection back to it.
            # Only the active session can be selected, so look the file up there.
            chosen_path = Path(paths[0]).resolve(strict=False) if paths else None
            chosen = next(
                (doc for doc in self._store.documents() if doc.resolved_path == chosen_path),
                None,
            )
            target = chosen or (added[0] if added else None)
            if target is not None:
                self._store.select_document(target.document_id)
            # E2: a file left out must not send the session's selection back to the tool.
            in_tool = self._stack.currentWidget() in self._tool_launch_pages.values()
            left_out = self._left_out(paths) if in_tool and target is None else []
            self._unlisted_source = left_out[0] if left_out else None
        self._refresh_workspace_views()
        if self._stack.currentWidget() is self._document_workspace:
            self._document_workspace.read_again_if_needed()
        self._autosave_workspace_session()

    def _add_documents_to_workspace(
        self,
        paths: Sequence[Path],
        *,
        source_kind: DocumentSourceKind,
        last_output_path: Path | None = None,
    ) -> tuple[WorkspaceDocument, ...]:
        added = self._workspace_controller.add_documents(
            paths,
            source_kind=source_kind,
            last_output_path=last_output_path,
        )
        if self._left_out(paths):
            self._tell_not_added(paths)
        return added

    def _open_recent_pdf(self, path: Path) -> None:
        if path not in self._settings.recent_pdfs():
            return
        if local_file_fingerprint(path) is None:  # Path.is_file raises on a lost share.
            show_status_message(self, tr("dashboard.recent.missing", self._locale))
            return
        self._add_workspace_files([path])
        if self._active_document(path) is None:
            self._tell_not_added([path])
            return
        self._open_document_workspace(selected_path=path)

    def _open_document_workspace(
        self,
        paths: Sequence[Path] = (),
        *,
        source_kind: DocumentSourceKind = "workspace",
        selected_path: Path | None = None,
        last_output_path: Path | None = None,
    ) -> None:
        added = self._add_documents_to_workspace(
            paths,
            source_kind=source_kind,
            last_output_path=last_output_path,
        )
        if selected_path is None and added:
            selected_path = added[0].path
        document = self._active_document(selected_path) if selected_path is not None else None
        if document is not None:
            self._store.select_document(document.document_id)
        self._refresh_workspace_views()
        if document is None and selected_path is not None:
            # E2: never show another document in place of the requested one.
            self._tell_not_added(paths or [selected_path])
        else:
            self._show_page("document")
            # Opened from the file manager or the side list, the PDF has no focus yet:
            # Page Down, Ctrl+F or Ctrl+P would do nothing until a click on the page.
            self._document_workspace.pdf_view().setFocus()
            self._document_workspace.read_again_if_needed()
        self._autosave_workspace_session()

    def _workspace_page_count_ready(self, path: Path, page_count: int) -> None:
        if self._workspace_controller.set_page_count_ready(path, page_count):
            self._refresh_workspace_views()

    def _workspace_page_count_failed(self, path: Path, reason: str = "") -> None:
        # B38: every count (reader, tool, source check) arrives here. A failure that
        # says nothing about the PDF (timeout, sandbox, cancellation, isolation)
        # leaves the document's status as it is; the job reports its own error.
        if reason not in _DOCUMENT_FAILURE_CODES:
            return
        if self._workspace_controller.set_page_count_failed(path, reason):
            self._refresh_workspace_views()

    def _refresh_workspace_views(self) -> None:
        self._sidebar.set_workspaces(
            self._store.workspaces(),
            self._store.active_workspace_id(),
        )
        self._sidebar.set_workspace_documents(
            self._store.documents(),
            self._store.selected_document_id(),
        )
        self._dashboard.set_workspace_documents(
            self._store.documents(),
            self._store.selected_document_id(),
        )
        self._sidebar.set_workspace_tools(self._workspace_tool_specs())
        current_page = self._stack.currentWidget()
        if current_page is not None:
            self._sync_page_workspace(current_page)

    def _autosave_workspace_session(self) -> None:
        self._persist_workspace_session()

    def _persist_workspace_session(self) -> None:
        self._workspace_controller.persist()

    def _workspace_tool_specs(self) -> tuple[ToolSpec, ...]:
        selected = self._store.selected_document()
        if selected is None:
            return ()
        return workspace_compatible_tool_specs(len(self._store.documents()))

    def _sync_page_workspace(self, page: QWidget) -> None:
        if page is self._document_workspace:
            self._sync_document_workspace()
            return
        documents_page = self._workspace_documents_pages.get(page)
        if documents_page is not None:
            documents_page.set_workspace_documents(self._store.documents())
        document_page = self._workspace_document_pages.get(page)
        if document_page is not None and self._unlisted_source is None:
            # E2/L1: a tool keeps the file it is processing. A sidebar selection
            # during a job applies once the job has finished (next sync).
            busy = getattr(document_page, "busy_document_paths", None)
            if busy is not None and busy():
                return
            document_page.set_workspace_document(self._store.selected_document())

    def _sync_document_workspace(self) -> None:
        document = self._store.selected_document()
        if document is None:
            self._document_workspace.set_document_context(None)
            self._navigation_controller.refresh_title()
            return
        context = self._document_context_for_document(document)
        self._document_workspace.set_document_context(
            context, page_count=document.page_count, document_id=document.document_id
        )

    def _selected_document_path(self) -> Path | None:
        if self._unlisted_source is not None:
            return self._unlisted_source
        selected = self._store.selected_document()
        return selected.path if selected is not None else None

    def _open_initial_documents(
        self,
        paths: tuple[Path, ...],
        selected_path: Path,
    ) -> bool:
        """False when the full session left files out, which is then announced."""

        # File classification is asynchronous. Keep the user's newer tool
        # and selection. An empty workspace selects its first addition.
        if paths and self._current_key() != "dashboard":
            self._add_documents_to_workspace(paths, source_kind="launcher")
            self._refresh_workspace_views()
            self._autosave_workspace_session()
        else:
            self._open_document_workspace(
                paths,
                source_kind="launcher" if paths else "workspace",
                selected_path=selected_path,
            )
        return not self._refused_when_full(paths)

    def _document_context_for_document(
        self,
        document: WorkspaceDocument,
    ) -> DocumentContext:
        return self._workspace_controller.document_context_for(document)

    def _build_tool_launch_context(
        self,
        key: str,
        *,
        source: ToolLaunchSource,
        return_to_document: bool,
    ) -> ToolLaunchContext | None:
        return self._workspace_controller.build_tool_launch_context(
            key,
            source=source,
            return_to_document=return_to_document,
        )

    def _password_job_finished(self, result: JobResult) -> None:
        viewer = self._document_workspace
        if result.success and viewer._current_path in result.output_files:
            viewer.load_document(viewer._current_path)

    def _open_generated_pdf(self, path: object) -> None:
        output_path = path if isinstance(path, Path) else Path(str(path))
        if output_path.suffix.lower() != ".pdf":
            return
        self._open_document_workspace(
            [output_path],
            source_kind="generated",
            selected_path=output_path,
            last_output_path=output_path,
        )

    def _workspace_document_is_busy(self, path: Path) -> bool:
        return self._busy_document_registry.is_busy(path)

    def _apply_preferences(
        self,
        locale: str,
        theme: str,
        reduce_motion: bool,
        update_checks: bool,
        pdf_opening_mode: str,
        open_last_pdf_on_startup: bool,
    ) -> None:
        del locale, pdf_opening_mode, open_last_pdf_on_startup
        self._theme_manager.set_reduce_motion(reduce_motion)
        normalized_theme = normalize_theme_preset(theme)
        if normalized_theme is not None:
            self._theme_manager.set_preset(normalized_theme)
        self._document_workspace.set_pdf_opening_mode(self._settings.pdf_opening_mode())
        neutral_names = self._settings.neutral_output_names()
        for field in self._stack.findChildren(OutputTargetField):
            field.set_neutral_names(neutral_names)
        self._sync_store_preferences()
        self._persist_workspace_session()
        if update_checks:
            self._refresh_update_status()
        else:
            self._update_controller.set_not_verified()

    def _finish_startup(self) -> None:
        self._startup_coordinator.finish_startup()

    def _apply_initial_setup_preferences(self, locale: str) -> None:
        # First run can finish after the initial PDF has already opened.
        first = self._store.active_workspace()
        previous_default = f"{tr('workspace.prefix', self._locale)} 1"
        self._locale = normalize_locale(locale)
        if len(self._store.workspaces()) == 1 and first.name == previous_default:
            self._store.rename_workspace(
                first.workspace_id, f"{tr('workspace.prefix', self._locale)} 1"
            )
        self._apply_locale()
        self._sync_store_preferences()
        self._refresh_workspace_views()

    def _sync_store_preferences(self) -> None:
        self._store.set_ui_preferences(
            locale=self._settings.language(),
            theme_preset=self._theme_manager.preference,
            reduce_motion=self._theme_manager.reduce_motion,
            update_checks_enabled=self._settings.automatic_update_checks(),
            pdf_opening_mode=self._settings.pdf_opening_mode(),
        )

    def _refresh_update_status(self) -> None:
        self._update_controller.refresh()

    def _start_manual_update_check(self, dialog: OptionsDialog) -> None:
        self._update_controller.start_manual_check(dialog)

    def _strip_message_box_button_icons(self, dialog: QMessageBox) -> None:
        empty_icon = QIcon()
        for button in dialog.buttons():
            button.setIcon(empty_icon)

    def _update_status_text(self) -> str:
        return self._update_controller.status_text()

    @property
    def _latest_update_result(self) -> UpdateCheckResult | None:
        return self._update_controller.latest_result

    @_latest_update_result.setter
    def _latest_update_result(self, result: UpdateCheckResult | None) -> None:
        self._update_controller.set_latest_result(result)

    def _translate_standard_controls(self) -> None:
        """Use the local Qt catalogue for standard buttons, menus and dialogs."""

        QApplication.removeTranslator(self._qt_translator)
        if self._locale == "en":
            return
        directory = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
        catalogue = directory / f"qtbase_{self._locale}.qm"
        if (
            directory.is_absolute()
            and catalogue.is_file()
            and self._qt_translator.load(str(catalogue))
        ):
            QApplication.installTranslator(self._qt_translator)

    def _apply_locale(self) -> None:
        self._translate_standard_controls()
        self._sidebar.set_locale(self._locale, get_display_version(self._locale))
        self._top_bar.set_locale(self._locale)
        for page in self._pages.values():
            cast(LocalizedPage, page).set_locale(self._locale)
        self._refresh_continue_tools()
        self._navigation_controller.refresh_title()

    def _current_key(self) -> str:
        return self._navigation_controller.current_key()

    def _page_title(self, key: str) -> str:
        if key == "dashboard":
            return tr("dashboard.home.heading", self._locale)
        if key == "community":
            return tr("community.title", self._locale)
        if key == "document":
            document = self._store.selected_document()
            if document is not None:
                return document.display_name
            return tr("document.title", self._locale)
        if key == "edit_pdf":
            return tr("annotate.heading", self._locale)
        spec = TOOL_SPECS_BY_KEY[key]
        return tr(spec.title_key, self._locale)

    def _navigation_entries(self) -> list[NavigationEntry]:
        return [NavigationEntry("dashboard", "nav.dashboard", "document")]


def global_tool_switcher_specs() -> tuple[ToolSpec, ...]:
    return tuple(
        spec
        for spec in sorted(TOOL_SPECS, key=lambda item: item.order)
        if spec.status == "available"
    )


def workspace_compatible_tool_specs(document_count: int) -> tuple[ToolSpec, ...]:
    if document_count <= 0:
        return ()
    specs: list[ToolSpec] = []
    for spec in sorted(TOOL_SPECS, key=lambda item: item.order):
        if spec.status != "available":
            continue
        if (
            spec.input_kind == "pdf_single"
            or spec.key == "create_from_pages"
            or (spec.input_kind == "pdf_multiple" and document_count >= 2)
        ):
            specs.append(spec)
    return tuple(specs)


def _dropped_pdf_paths(mime_data: QMimeData) -> list[Path]:
    return [
        Path(url.toLocalFile())
        for url in mime_data.urls()
        if url.isLocalFile() and url.toLocalFile().lower().endswith(".pdf")
    ]


def has_tool_page(spec: ToolSpec) -> bool:
    """Whether `build_tool_page` creates a page for `spec` (without creating it)."""

    return (
        spec.key == "compare_pdf"
        or spec.view_kind == "workflow"
        or (spec.view_kind == "operation" and spec.operation is not None)
        or spec.operation is OperationType.REMOVE_METADATA
    )


class _LazyPages(Mapping[str, QWidget]):
    """Pages by route key; a tool page is created the first time it is asked for.

    Iteration (`items`, `values`) only sees pages that exist, so locale changes,
    shutdown and lookups never create pages; `in` tells whether a key can open.
    """

    def __init__(
        self,
        built: dict[str, QWidget],
        factories: dict[str, Callable[[], QWidget | None]],
        on_built: Callable[[str, QWidget], None],
    ) -> None:
        self._built = dict(built)
        self._factories = {k: f for k, f in factories.items() if k not in self._built}
        self._on_built = on_built

    def __contains__(self, key: object) -> bool:
        return key in self._built or key in self._factories

    def __getitem__(self, key: str) -> QWidget:
        page = self.get(key)
        if page is None:
            raise KeyError(key)
        return page

    def get(self, key: str, default: QWidget | None = None) -> QWidget | None:
        page = self._built.get(key)
        if page is not None:
            return page
        factory = self._factories.pop(key, None)
        if factory is None:
            return default
        page = factory()
        if page is None:
            return default
        self._built[key] = page
        self._on_built(key, page)
        return page

    def items(self):  # noqa: ANN201 - dict view
        return self._built.items()

    def values(self):  # noqa: ANN201 - dict view
        return self._built.values()

    def keys(self):  # noqa: ANN201 - dict view
        return self._built.keys()

    def __iter__(self):  # noqa: ANN204
        return iter(self._built)

    def __len__(self) -> int:
        return len(self._built)


def build_tool_page(spec: ToolSpec, locale: Locale, settings: AppSettings) -> QWidget | None:
    """Create the page that serves one registered tool, or None when it has no page."""

    if spec.key == "scan_to_pdf":
        return ScannerPdfPage(locale, settings)
    if spec.key == "create_from_pages":
        return ComposePdfPage(locale, settings)
    if spec.key == "word_to_pdf":
        return OfficePdfPage("word", locale, settings)
    if spec.key == "excel_to_pdf":
        return OfficePdfPage("excel", locale, settings)
    if spec.key == "powerpoint_to_pdf":
        return OfficePdfPage("powerpoint", locale, settings)
    if spec.key == "html_to_pdf":
        return CreatePdfPage(locale, settings, html_only=True)
    if spec.key == "sign_pdf":
        return PasswordPdfPage(OperationType.PROTECT_PDF, locale, settings, signatures=True)
    if spec.key == "compare_pdf":
        return ComparePdfPage(locale, settings)
    if spec.view_kind == "viewer":
        return None
    if spec.view_kind == "operation" and spec.operation is OperationType.CREATE_PDF:
        return CreatePdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.CONVERT_PDF:
        return ConvertPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.COMPRESS_PDF:
        return CompressPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.OCR_PDF:
        return OcrPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.EDIT_PDF:
        return EditPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.REDACT_PDF:
        return RedactPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.WATERMARK_PDF:
        return WatermarkPdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation in {
        OperationType.PROTECT_PDF,
        OperationType.UNLOCK_PDF,
    }:
        return PasswordPdfPage(cast(OperationType, spec.operation), locale, settings)
    if spec.operation is OperationType.FILL_FORM:
        return FormsPdfPage(locale, settings)
    if spec.operation is OperationType.REMOVE_METADATA:
        return SharePdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.MERGE_PDFS:
        return MergePdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.ROTATE_PAGES:
        return RotatePdfPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.INSERT_PDF_PAGES:
        return InsertPdfPagesPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation is OperationType.INSERT_BLANK_PAGE:
        return InsertBlankPage(locale, settings)
    if spec.view_kind == "operation" and spec.operation in {
        OperationType.SPLIT_BY_RANGES,
        OperationType.EXTRACT_PAGES,
        OperationType.REMOVE_PAGES,
    }:
        return VisualPageOperationPage(cast(OperationType, spec.operation), locale, settings)
    if spec.view_kind == "operation" and spec.operation is not None:
        return PageOperationPage(spec.operation, locale, settings)
    # Planned tools have no page: no menu, card or switcher can open them.
    return None
