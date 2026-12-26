from __future__ import annotations

from dataclasses import dataclass, field

from priveopdf.domain.links import plain_line

CATEGORIES = (
    "comments",
    "links",
    "widgets",
    "attachments",
    "forms",
    "internal_navigation",
    "external_references",
    "active_actions",
    "unknown_actions",
    "signatures",
    "empty_signatures",
    "jpeg_metadata",
    "alternate_texts",
)
# Ordered page indices only. The report never transports document text from the scan.
PAGE_SIGNALS = (
    "hidden",
    "clipped",
    "covered",
    "faint",
    "tiny",
    "outside_text",
    "alternate",
    "cropped",
    "hidden_note",
    "thumbnail",
    "layer",
    "pending_redaction",
)
MAX_SCAN_PAGES = 500
EDITABLE_INFO = ("Title", "Author", "Subject", "Keywords")
COMMON_INFO = (
    *EDITABLE_INFO,
    "Creator",
    "Producer",
    "CreationDate",
    "ModDate",
)
STATES = {"absent", "present", "unreadable", "limited", "not_analyzed"}


def validate_metadata_edits(values: object) -> tuple[str | None, ...]:
    """One value per EDITABLE_INFO field. None keeps it, an empty string removes it."""
    if not isinstance(values, tuple) or len(values) != len(EDITABLE_INFO):
        raise ValueError("expected one value per editable property")
    if all(value is None for value in values):
        raise ValueError("no edit selected")
    for value in values:
        if value is not None and (
            not isinstance(value, str) or len(value) > 256 or not plain_line(value)
        ):
            raise ValueError("invalid metadata value")
    return values


@dataclass(frozen=True, repr=False)
class MetadataProperty:
    origin: str
    name: str
    value: str
    truncated: bool = False


@dataclass(frozen=True, repr=False)
class ShareInspection:
    page_count: int | None = None
    size_bytes: int = 0
    encrypted: bool = False
    info_state: str = "not_analyzed"
    xmp_state: str = "not_analyzed"
    properties: tuple[MetadataProperty, ...] = field(default=(), repr=False)
    counts: tuple[int, ...] = (0,) * len(CATEGORIES)
    complete: bool = False
    warnings: tuple[str, ...] = ()
    page_signals: tuple[tuple[str, tuple[int, ...]], ...] = ()

    def count(self, category: str) -> int:
        return self.counts[CATEGORIES.index(category)]
