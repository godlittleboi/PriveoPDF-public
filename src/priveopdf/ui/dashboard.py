from __future__ import annotations

import unicodedata
from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QMenu,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings, HistoryKind
from priveopdf.domain.jobs import OperationType, component_installed
from priveopdf.ui.components import (
    ElidedLabel,
    PdfDropZone,
    PrimaryButton,
    SecondaryButton,
    SurfacePanel,
    ToolCard,
)
from priveopdf.ui.components.catalog_icon import CatalogIcon
from priveopdf.ui.components.pdf_input import choose_pdf_files
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SIZES, SPACING
from priveopdf.ui.tool_specs import TOOL_SPECS, TOOL_SPECS_BY_KEY, TOOL_SPECS_BY_OPERATION, ToolSpec
from priveopdf.ui.workspace_state import WorkspaceDocument, preloads_open_documents

# Keep a single button per tool, including the shortcuts at the front of the grid.
_FIRST = ("merge", "split", "compress", "convert_pdf", "edit_pdf", "sign_pdf", "view")
_FILTERS = ("all", "organize", "edit", "convert", "optimize", "security")


def _family(spec: ToolSpec) -> str:
    group = spec.dashboard_group.removeprefix("dashboard.group.").removesuffix("_pdf")
    return "convert" if group.startswith("convert_") else group


def _card_title(spec: ToolSpec, locale: Locale) -> str:
    if spec.key in ("word_to_pdf", "powerpoint_to_pdf", "excel_to_pdf"):
        return tr("dashboard.home." + spec.key, locale)
    title = tr(spec.title_key, locale).lower()
    for acronym in ("pdf", "ocr", "html"):
        title = title.replace(acronym, acronym.upper())
    return title[:1].upper() + title[1:]


def _normalized(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c)
    )


class Dashboard(QWidget):
    tool_requested = Signal(str)
    workspace_files_added = Signal(list)
    recent_requested = Signal(object)

    def __init__(self, locale: Locale = "en", settings: AppSettings | None = None) -> None:
        super().__init__()
        self.setObjectName("Dashboard")
        self._locale = locale
        self._settings = settings or AppSettings()
        self._cards: dict[str, ToolCard] = {}
        self._family = "all"
        self._filters: dict[str, SecondaryButton] = {}
        self._results: list[str] = []
        self._columns = 0
        self._tile_height = 0
        self._workspace_documents: tuple[WorkspaceDocument, ...] = ()
        self._selected_document_id: str | None = None
        self._recommended_key: str | None = None
        self._planned_rows: list[tuple[QLabel, ToolSpec]] = []

        scroll = QScrollArea()
        self._scroll = scroll
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        scroll.setWidget(content)

        self._dropzone = PdfDropZone(locale=locale, compact=True)
        self._dropzone.files_dropped.connect(self._handle_files)
        self._dropzone.browse_requested.connect(self._browse_files)

        # Context of the open documents; the sidebar keeps the document list itself.
        self._ready_panel = SurfacePanel(role="success")
        self._ready_panel.setObjectName("DashboardReadyPanel")
        # Stack the document name under its heading, beside the actions. This
        # keeps the last tool row visible without reducing title or button sizes.
        ready_layout = QHBoxLayout(self._ready_panel)
        ready_layout.setContentsMargins(SPACING["lg"], SPACING["md"], SPACING["lg"], SPACING["md"])
        ready_layout.setSpacing(SPACING["md"])
        heading = QVBoxLayout()
        heading.setSpacing(SPACING["xs"])
        self._ready_title = QLabel()
        self._ready_title.setObjectName("SectionTitle")
        self._ready_summary = ElidedLabel()
        self._ready_summary.setObjectName("HelpText")
        heading.addWidget(self._ready_title)
        heading.addWidget(self._ready_summary)
        actions = QHBoxLayout()
        actions.setSpacing(SPACING["md"])
        self._recommended_label = QLabel()
        self._recommended_label.setObjectName("MutedText")
        self._recommended_button = PrimaryButton()
        self._recommended_button.setObjectName("DashboardNext")
        self._recommended_button.clicked.connect(self._open_recommended_tool)
        self._add_files_button = SecondaryButton()
        self._add_files_button.setObjectName("DashboardAdd")
        self._add_files_button.clicked.connect(self._browse_files)
        actions.addWidget(self._recommended_label)
        actions.addWidget(self._recommended_button)
        actions.addWidget(self._add_files_button)
        ready_layout.addLayout(heading, 1)
        ready_layout.addLayout(actions)
        self._ready_panel.setVisible(False)

        layout = QVBoxLayout(content)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)
        layout.setContentsMargins(SPACING["xl"], SPACING["lg"], SPACING["xl"], SPACING["lg"])
        layout.setSpacing(SPACING["sm"])
        layout.addWidget(self._dropzone)
        layout.addWidget(self._ready_panel)

        self._catalog_host = QWidget()
        catalog_layout = QVBoxLayout(self._catalog_host)
        catalog_layout.setContentsMargins(0, 0, 0, 0)
        catalog_layout.setSpacing(SPACING["md"])
        catalog_header = QHBoxLayout()
        catalog_header.setSpacing(SPACING["xs"])
        self._family_box = QComboBox()
        self._family_box.setObjectName("DashboardFamilies")
        self._filter_group = QButtonGroup(self)
        for index, family in enumerate(_FILTERS):
            button = SecondaryButton()
            button.setObjectName("DashboardFilter")
            button.setCheckable(True)
            self._filter_group.addButton(button, index)
            self._filters[family] = button
            self._family_box.addItem("", family)
            catalog_header.addWidget(button)
        self._family_box.activated.connect(self._choose_family)
        self._filter_group.idClicked.connect(self._choose_family)
        self._filters["all"].setChecked(True)
        catalog_header.addWidget(self._family_box)
        catalog_header.addStretch()
        self._search_input = QLineEdit()
        self._search_input.setObjectName("DashboardToolSearch")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.setMaximumWidth(SIZES["catalog_search"])
        lens = CatalogIcon("search", self._search_input)
        lens.setFixedSize(*(SIZES["catalog_lens"],) * 2)
        lens.move(SPACING["md"], (SIZES["button"] - lens.width()) // 2)
        self._search_input.setFixedHeight(SIZES["button"])
        self._search_input.textChanged.connect(self._filter_available_tools)
        self._search_input.returnPressed.connect(self._open_first)
        find = QShortcut(QKeySequence.StandardKey.Find, self)
        find.activated.connect(self._focus_search)
        self._recent_button = SecondaryButton()
        self._recent_menu = QMenu(self._recent_button)
        self._recent_button.setMenu(self._recent_menu)
        self._recent_menu.aboutToShow.connect(self._populate_recent_menu)
        self._operations_button = SecondaryButton()
        self._operations_menu = QMenu(self._operations_button)
        self._operations_button.setMenu(self._operations_menu)
        self._operations_menu.aboutToShow.connect(self._populate_operations_menu)
        catalog_header.addWidget(self._recent_button)
        catalog_header.addWidget(self._operations_button)
        catalog_header.addWidget(self._search_input, 1)
        catalog_layout.addLayout(catalog_header)
        self._catalog_grid = self._build_catalog()
        catalog_layout.addLayout(self._catalog_grid)
        self._empty = QLabel()
        self._empty.setObjectName("SectionTitle")
        self._clear = SecondaryButton()
        self._clear.clicked.connect(self._reset_search)
        catalog_layout.addWidget(self._empty, 0, Qt.AlignmentFlag.AlignHCenter)
        catalog_layout.addWidget(self._clear, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._catalog_host)

        self._planned_toggle = SecondaryButton()
        self._planned_toggle.setVisible(bool(_planned_dashboard_groups()))
        self._planned_toggle.setObjectName("DashboardPlannedToggle")
        self._planned_toggle.clicked.connect(self._toggle_planned_panel)
        layout.addWidget(self._planned_toggle, 0, Qt.AlignmentFlag.AlignLeft)
        self._planned_panel = SurfacePanel(soft=True, role="neutral")
        self._planned_panel.setObjectName("DashboardPlannedPanel")
        planned_layout = QVBoxLayout(self._planned_panel)
        planned_layout.setContentsMargins(*(SPACING["lg"],) * 4)
        planned_layout.setSpacing(SPACING["sm"])
        self._planned_intro = QLabel()
        self._planned_intro.setObjectName("HelpText")
        self._planned_intro.setWordWrap(True)
        planned_layout.addWidget(self._planned_intro)
        for group_key, specs in _planned_dashboard_groups():
            planned_layout.addWidget(_group_label(group_key, "SectionTitle"))
            for spec in specs:
                row = QLabel()
                row.setObjectName("HelpText")
                row.setWordWrap(True)
                row.setProperty("toolKey", spec.key)
                planned_layout.addWidget(row)
                self._planned_rows.append((row, spec))
        self._planned_panel.setVisible(False)
        layout.addWidget(self._planned_panel)
        layout.addStretch(1)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.addWidget(scroll)
        self.set_locale(locale)
        self.refresh_history_controls()

    def refresh_history_controls(self) -> None:
        self._recent_menu.clear()
        self._operations_menu.clear()
        self._recent_button.setVisible(self._settings.history_enabled("recent"))
        self._operations_button.setVisible(self._settings.history_enabled("operations"))
        self._adapt_catalog()

    def _populate_recent_menu(self) -> None:
        menu = self._recent_menu
        menu.clear()
        paths = self._settings.recent_pdfs()
        names = [path.name for path in paths]
        for path in paths:
            text = path.name if names.count(path.name) == 1 else str(path)
            label = menu.fontMetrics().elidedText(
                text, Qt.TextElideMode.ElideMiddle, self.width() // 2
            )
            action = menu.addAction(label.replace("&", "&&"))
            action.triggered.connect(partial(self._request_recent, path))
        self._add_history_footer(menu, "recent")

    def _request_recent(self, path: Path) -> None:
        self.recent_requested.emit(path)

    def _populate_operations_menu(self) -> None:
        menu = self._operations_menu
        menu.clear()
        for stamp, operation in self._settings.operation_history():
            spec = TOOL_SPECS_BY_OPERATION.get(operation)
            if operation is OperationType.COPY_PDF:
                title = tr("document.copy", self._locale)
            elif spec is not None:
                title = tr(spec.title_key, self._locale)
            else:
                continue
            menu.addAction(f"{stamp} · {title}").setEnabled(False)
        self._add_history_footer(menu, "operations")

    def _add_history_footer(self, menu: QMenu, kind: HistoryKind) -> None:
        if menu.isEmpty():
            menu.addAction(tr("dashboard.history.empty", self._locale)).setEnabled(False)
            return
        menu.addSeparator()
        clear = menu.addAction(tr("dashboard.history.clear", self._locale))
        clear.triggered.connect(partial(self._settings.clear_history, kind))

    def _build_catalog(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(SPACING["sm"])
        specs = sorted(
            _available_dashboard_specs(),
            key=lambda spec: _FIRST.index(spec.key) if spec.key in _FIRST else len(_FIRST),
        )
        for spec in specs:
            card = ToolCard(
                spec.key,
                tr(spec.title_key, self._locale),
                tr(spec.description_key, self._locale),
                spec.icon,
                spec.role,
                compact=True,
                parent=self._catalog_host,
            )
            card.activated.connect(self.tool_requested.emit)
            self._cards[spec.key] = card
        return grid

    def _focus_search(self) -> None:
        self._search_input.setFocus()
        self._search_input.selectAll()

    def _open_first(self) -> None:
        if self._results and self._search_input.text().strip():
            self._cards[self._results[0]].click()

    def _reset_search(self) -> None:
        self._choose_family(0)
        self._focus_search()

    def _choose_family(self, index: int) -> None:
        self._family = _FILTERS[index]
        self._family_box.setCurrentIndex(index)
        self._filters[self._family].setChecked(True)
        if self._search_input.text():
            self._search_input.clear()
        else:
            self._filter_available_tools("")

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._adapt_catalog()

    def _adapt_catalog(self) -> None:
        width = self.width() - 2 * SPACING["xl"]
        history = sum(
            b.sizeHint().width() + SPACING["xs"]
            for b in (self._recent_button, self._operations_button)
            if not b.isHidden()
        )
        compact = width - history < SIZES["catalog_compact"]
        self._family_box.setVisible(compact)
        for button in self._filters.values():
            button.setVisible(not compact)
        columns = (
            5 if width >= SIZES["catalog_wide"] else max(1, min(4, width // SIZES["catalog_tile"]))
        )
        # Base row height on the full catalogue so a search never enlarges its cards.
        rows = (len(self._cards) + columns - 1) // columns
        gap = SPACING["sm"]
        reserved = (
            2 * SPACING["lg"]
            + SIZES["catalog_header"]
            + SIZES["button"]
            + SPACING["md"]
            + gap * rows
        )
        tile = min(
            SIZES["catalog_max_height"],
            max(SIZES["tool_card_compact_min"], (self.height() - reserved) // rows),
        )
        if tile == self._tile_height and columns == self._columns:
            return
        if tile != self._tile_height:
            self._tile_height = tile
            for card in self._cards.values():
                card.set_catalog_height(tile)
        for column in range(max(columns, self._columns)):
            self._catalog_grid.setColumnStretch(column, int(column < columns))
        self._columns = columns
        # Clear Qt's cached height-for-width after a change to the row height.
        self._place_catalog()

    def _handle_files(self, files: list) -> None:
        self.workspace_files_added.emit(files)

    def _browse_files(self) -> None:
        pdfs = choose_pdf_files(self, multiple=True, locale=self._locale, settings=self._settings)
        if pdfs:
            self.workspace_files_added.emit(pdfs)

    def set_workspace_documents(
        self,
        documents: tuple[WorkspaceDocument, ...],
        selected_document_id: str | None = None,
    ) -> None:
        self._workspace_documents = documents
        self._selected_document_id = selected_document_id
        self._refresh_ready_panel()

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        self._recent_button.setText(tr("dashboard.recent", locale))
        self._operations_button.setText(tr("dashboard.operations", locale))
        for index, family in enumerate(_FILTERS):
            name = tr("dashboard.home." + family, locale)
            self._filters[family].setText(name)
            self._family_box.setItemText(index, name)
        self._family_box.setAccessibleName(tr("dashboard.tools.available", locale))
        self._empty.setText(tr("dashboard.home.none", locale))
        self._clear.setText(tr("dashboard.home.clear", locale))
        self._search_input.setPlaceholderText(tr("dashboard.home.search", locale))
        self._search_input.setToolTip(tr("dashboard.search.accessible", locale) + " (Ctrl+F)")
        self._search_input.setAccessibleName(tr("dashboard.search.accessible", locale))
        self._planned_intro.setText(tr("dashboard.planned.intro", locale))
        self._dropzone.set_locale(locale)
        self._recommended_label.setText(tr("dashboard.ready.recommended_action", locale))
        self._add_files_button.setText(tr("dashboard.ready.add_files", locale))
        self._add_files_button.setToolTip(tr("dashboard.ready.add_files.tooltip", locale))
        for label in self.findChildren(QLabel):
            group_key = label.property("groupKey")
            if isinstance(group_key, str):
                label.setText(tr(group_key, locale))
        for spec in TOOL_SPECS:
            card = self._cards.get(spec.key)
            if card is not None:
                card.set_text(tr(spec.title_key, locale), tr(spec.description_key, locale))
                card.set_catalog_text(
                    _card_title(spec, locale), tr("dashboard.caption." + spec.key, locale)
                )
        for row, spec in self._planned_rows:
            stage = tr(f"dashboard.planned.stage.{spec.roadmap_stage}", locale)
            row.setText(
                tr(
                    "dashboard.planned.item",
                    locale,
                    title=tr(spec.title_key, locale),
                    description=tr(spec.description_key, locale),
                    stage=stage,
                )
            )
        self._refresh_ready_panel()
        self._adapt_catalog()
        self._filter_available_tools(self._search_input.text())
        self._refresh_planned_toggle()

    def _refresh_ready_panel(self) -> None:
        documents = self._workspace_documents
        self._dropzone.setVisible(not documents)
        self._ready_panel.setVisible(bool(documents))
        if not documents:
            self._recommended_key = None
            return
        count = len(documents)
        title_key = "dashboard.ready.single_title" if count == 1 else "dashboard.ready.multi_title"
        self._ready_title.setText(tr(title_key, self._locale, count=count))
        selected = next(
            (item for item in documents if item.document_id == self._selected_document_id),
            documents[0],
        )
        self._ready_summary.setText(_document_summary_text(selected, count > 1, self._locale))
        self._recommended_key = _recommended_tool_key(documents, selected)
        spec = TOOL_SPECS_BY_KEY.get(self._recommended_key or "")
        self._recommended_label.setVisible(spec is not None)
        self._recommended_button.setVisible(spec is not None)
        if spec is not None:
            self._recommended_button.setText(tr(spec.title_key, self._locale))
            self._recommended_button.setToolTip(tr(spec.description_key, self._locale))

    def _open_recommended_tool(self) -> None:
        if self._recommended_key is not None:
            self.tool_requested.emit(self._recommended_key)

    def _filter_available_tools(self, query: str) -> None:
        """Show matching tools; the grid recompacts without empty cells (L7, B34)."""

        normalized = _normalized(query.strip())
        keywords = {
            "create_pdf": (
                "jpg jpeg png txt htm html docx odt xlsx ods pptx odp "
                "excel calc word writer powerpoint impress"
            ),
            "convert_pdf": (
                "jpg jpeg png txt docx xlsx pptx odt ods odp "
                "word excel powerpoint writer calc impress"
                + (" pdfa verapdf" if component_installed("pdfa") else "")
            ),
            "protect": "pkcs#12 p12 pfx sha256",
            "sign_pdf": "pkcs#12 p12 pfx sha256",
            "scan_to_pdf": "sane scanner usb adf",
            "word_to_pdf": "word libreoffice writer",
            "excel_to_pdf": "excel calc libreoffice",
            "powerpoint_to_pdf": "powerpoint impress libreoffice",
            "html_to_pdf": "html htm css",
            "rotate": tr("search.rotate", self._locale),
            "edit_pdf": tr("search.edit", self._locale),
            "watermark": tr("search.numbers", self._locale),
            "ocr_pdf": tr("search.language", self._locale),
            "view": tr("search.bookmarks", self._locale),
        }
        if normalized and self._family != "all":
            self._family = "all"
            self._family_box.setCurrentIndex(0)
            self._filters["all"].setChecked(True)
        self._results = []
        words = normalized.split()
        title_matches: set[str] = set()
        for key, card in self._cards.items():
            spec = TOOL_SPECS_BY_KEY[key]
            if self._family not in ("all", _family(spec)):
                continue
            if normalized:
                searchable = _normalized(
                    " ".join(
                        (
                            card.accessibleName(),
                            card.accessibleDescription(),
                            _card_title(spec, self._locale),
                            tr("dashboard.caption." + key, self._locale),
                            keywords.get(key, ""),
                        )
                    )
                )
                if not all(word in searchable for word in words):
                    continue
                titles = _normalized(card.accessibleName() + " " + _card_title(spec, self._locale))
                if all(word in titles for word in words):
                    title_matches.add(key)
            self._results.append(key)
        self._results.sort(key=lambda key: key not in title_matches)
        self._place_catalog()
        self._scroll.verticalScrollBar().setValue(0)

    def _place_catalog(self) -> None:
        grid = self._catalog_grid
        while grid.count():
            grid.takeAt(0)
        for key, card in self._cards.items():
            card.setVisible(key in self._results)
        for index, key in enumerate(self._results):
            grid.addWidget(self._cards[key], index // self._columns, index % self._columns)
        previous: QWidget = self._search_input
        for key in self._results:
            QWidget.setTabOrder(previous, self._cards[key])
            previous = self._cards[key]
        self._empty.setVisible(not self._results)
        self._clear.setVisible(not self._results)

    def _toggle_planned_panel(self) -> None:
        self._planned_panel.setHidden(not self._planned_panel.isHidden())
        self._refresh_planned_toggle()

    def _refresh_planned_toggle(self) -> None:
        key = (
            "dashboard.planned.hide"
            if not self._planned_panel.isHidden()
            else "dashboard.planned.show"
        )
        self._planned_toggle.setText(tr(key, self._locale))
        self._planned_toggle.setToolTip(tr(f"{key}.tooltip", self._locale))


def _group_label(group_key: str, object_name: str) -> QLabel:
    label = QLabel()
    label.setObjectName(object_name)
    label.setProperty("groupKey", group_key)
    return label


def _available_dashboard_specs() -> tuple[ToolSpec, ...]:
    return tuple(
        spec
        for spec in sorted(TOOL_SPECS, key=lambda item: item.order)
        if spec.status == "available" and spec.dashboard_visibility == "primary"
    )


def _planned_dashboard_groups() -> tuple[tuple[str, tuple[ToolSpec, ...]], ...]:
    groups: dict[str, list[ToolSpec]] = {}
    for spec in sorted(TOOL_SPECS, key=lambda item: item.order):
        if spec.status != "pending":
            continue
        if spec.dashboard_visibility == "roadmap_only" and spec.category == "intelligence":
            continue
        if spec.dashboard_visibility not in {"pending_dashboard", "roadmap_only"}:
            continue
        groups.setdefault(spec.dashboard_group, []).append(spec)
    return tuple((group, tuple(specs)) for group, specs in groups.items())


def _pending_dashboard_groups() -> tuple[tuple[str, tuple[ToolSpec, ...]], ...]:
    """Compatibility alias for registry-level contracts predating the compact list."""

    return _planned_dashboard_groups()


def _recommended_tool_key(
    documents: tuple[WorkspaceDocument, ...], selected: WorkspaceDocument | None = None
) -> str | None:
    """The next step the open documents call for; reading one PDF by default.

    A protected selected PDF comes first: no other tool can read it before unlocking.
    The protection is known once a reader or a tool has tried to open the document.
    """

    if not documents:
        return None
    if selected is not None and selected.page_count_status == "locked":
        key = "unlock_pdf"
    elif preloads_open_documents(documents):
        # L5: Merge is suggested when it takes the open documents (2 to 4, readable).
        key = "merge"
    elif (selected or documents[0]).page_count_status == "error":
        # The recommendation opens the selected document: test that one.
        return None
    else:
        key = "view"
    spec = TOOL_SPECS_BY_KEY.get(key)
    return spec.key if spec is not None and spec.available else None


def _document_summary_text(
    document: WorkspaceDocument,
    selected: bool,
    locale: Locale,
) -> str:
    details: list[str] = []
    if selected:
        details.append(tr("dashboard.ready.selected_file", locale))
    if document.page_count_status == "locked":
        details.append(tr("document.status.locked", locale))
    if document.page_count is not None:
        page_count_key = (
            "dashboard.ready.page_count_one"
            if document.page_count == 1
            else "dashboard.ready.page_count_many"
        )
        details.append(tr(page_count_key, locale, count=document.page_count))
    if not details:
        return document.display_name
    return f"{document.display_name} - {' - '.join(details)}"
