from __future__ import annotations

import math
import os
import re
import stringprep
import sys
import unicodedata
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Literal, cast

from priveopdf.domain.edits import Mark, TextChange, check_marks
from priveopdf.domain.forms import FormField, empty_required, validate_fields
from priveopdf.domain.ocr_languages import validate_ocr_languages
from priveopdf.domain.page_ranges import PageRange
from priveopdf.domain.paper_sizes import validate_page_dimension_mm
from priveopdf.domain.share_inspection import validate_metadata_edits

MAX_OPTION_SEQUENCE_ITEMS = 100_000
MAX_PAGE_NUMBER = 10_000_000
MAX_BASE_NAME_CHARS = 255


class OperationType(StrEnum):
    COPY_PDF = "copy_pdf"
    CREATE_PDF = "create_pdf"
    CONVERT_PDF = "convert_pdf"
    FILL_FORM = "fill_form"
    REMOVE_METADATA = "remove_metadata"
    PHOTOCOPY_PDF = "photocopy_pdf"
    OCR_PDF = "ocr_pdf"
    EDIT_PDF = "edit_pdf"
    REDACT_PDF = "redact_pdf"
    WATERMARK_PDF = "watermark_pdf"
    SIGN_PDF = "sign_pdf"
    PROTECT_PDF = "protect_pdf"
    UNLOCK_PDF = "unlock_pdf"
    COMPRESS_PDF = "compress_pdf"
    MERGE_PDFS = "merge_pdfs"
    EXTRACT_PAGES = "extract_pages"
    REMOVE_PAGES = "remove_pages"
    SPLIT_BY_RANGES = "split_by_ranges"
    ROTATE_PAGES = "rotate_pages"
    REORDER_PAGES = "reorder_pages"
    INSERT_PDF_PAGES = "insert_pdf_pages"
    INSERT_BLANK_PAGE = "insert_blank_page"


type NamingStrategy = Literal["explicit"]
type CompressionProfile = Literal["lossless", "strong", "repair", "recover"]
COMPRESSION_PROFILES: tuple[CompressionProfile, ...] = ("lossless", "strong", "repair", "recover")
IMAGE_RESOLUTIONS = (72, 96, 150, 200, 300)
JPEG_QUALITY_DEFAULT = 85
JPEG_QUALITY_MIN = 40
JPEG_QUALITY_MAX = 95
type ConversionFormat = Literal[
    "jpg", "png", "txt", "odt", "ods", "odp", "docx", "xlsx", "pptx", "pdfa"
]
CONVERSION_FORMATS = ("jpg", "png", "txt", "odt", "ods", "odp", "docx", "xlsx", "pptx", "pdfa")
TEXT_FORMATS = frozenset({"txt", "odt", "ods", "docx", "xlsx"})
CONVERSION_MAX_PAGES = 500
CONVERSION_MAX_TXT_PAGES = 2_000
CONVERSION_MAX_BYTES = 256 * 1024 * 1024
CONVERSION_MAX_TEXT_BYTES = 16 * 1024 * 1024
# 500 pages at 300 dpi take nearly 3 minutes on a fast computer. The Convert
# page and the batch queue apply this same delay, also as their CPU time.
CONVERSION_TIMEOUT_SECONDS = 600


class _OptionsMapping(Mapping[str, object]):
    operation: OperationType

    def as_dict(self) -> dict[str, object]:
        return {
            field_name: value
            for field_name, value in vars(self).items()
            if field_name != "operation" and value is not None
        }

    def __getitem__(self, key: str) -> object:
        try:
            return self.as_dict()[key]
        except KeyError:
            raise KeyError(key) from None

    def __iter__(self) -> Iterator[str]:
        return iter(self.as_dict())

    def __len__(self) -> int:
        return len(self.as_dict())

    def __eq__(self, other: object) -> bool:
        if isinstance(other, _OptionsMapping) and self.operation is not other.operation:
            return False
        if not isinstance(other, Mapping):
            return False
        return self.as_dict() == dict(other.items())


def conversion_page_limit(output_format: ConversionFormat) -> int:
    """Only plain text extraction streams directly into the bounded output."""
    return CONVERSION_MAX_TXT_PAGES if output_format == "txt" else CONVERSION_MAX_PAGES


@dataclass(frozen=True, eq=False)
class MergeOptions(_OptionsMapping):
    output_path: Path | None = None
    operation: Literal[OperationType.MERGE_PDFS] = field(
        default=OperationType.MERGE_PDFS,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class ExtractOptions(_OptionsMapping):
    page_numbers: tuple[int, ...]
    output_path: Path | None = None
    operation: Literal[OperationType.EXTRACT_PAGES] = field(
        default=OperationType.EXTRACT_PAGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_page_sequence(self.page_numbers, "page_numbers")
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class RemoveOptions(_OptionsMapping):
    page_numbers: tuple[int, ...]
    output_path: Path | None = None
    operation: Literal[OperationType.REMOVE_PAGES] = field(
        default=OperationType.REMOVE_PAGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_page_sequence(self.page_numbers, "page_numbers")
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class SplitOptions(_OptionsMapping):
    ranges: tuple[PageRange, ...] | None = None
    page_groups: tuple[tuple[int, ...], ...] | None = None
    base_name: str | None = None
    operation: Literal[OperationType.SPLIT_BY_RANGES] = field(
        default=OperationType.SPLIT_BY_RANGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        if (self.ranges is None) == (self.page_groups is None):
            raise ValueError("split options require exactly one split plan")
        if self.ranges is not None:
            _validate_page_ranges(self.ranges)
        if self.page_groups is not None:
            _validate_page_groups(self.page_groups)
        if self.base_name is not None:
            if not isinstance(self.base_name, str):
                raise TypeError("base_name must be a string or None")
            if (
                not self.base_name
                or self.base_name != self.base_name.strip()
                or len(self.base_name) > MAX_BASE_NAME_CHARS
            ):
                raise ValueError("base_name must be a bounded non-empty string")


MAX_CROP_MARGIN = 45
# Display order, clockwise from the left. Percentages of the current visible box.
type CropMargins = tuple[int, int, int, int]


@dataclass(frozen=True, eq=False)
class RotateOptions(_OptionsMapping):
    page_numbers: tuple[int, ...]
    angle: int
    output_path: Path | None = None
    crop_margins: CropMargins | None = None
    source_identity: tuple[int, ...] | None = None
    operation: Literal[OperationType.ROTATE_PAGES] = field(
        default=OperationType.ROTATE_PAGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_page_sequence(self.page_numbers, "page_numbers")
        if not _is_strict_int(self.angle) or self.angle not in {0, 90, 180, 270}:
            raise ValueError("angle must be 0, 90, 180 or 270")
        if self.crop_margins is not None and (
            self.angle != 0
            or not isinstance(self.crop_margins, tuple)
            or len(self.crop_margins) != 4
            or any(type(v) is not int or not 0 <= v <= MAX_CROP_MARGIN for v in self.crop_margins)
            or not any(self.crop_margins)
        ):
            raise ValueError("invalid crop margins or simultaneous rotation")
        if self.source_identity is not None and (
            self.crop_margins is None
            or not isinstance(self.source_identity, tuple)
            or len(self.source_identity) != 5
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid crop preview identity")
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class ReorderOptions(_OptionsMapping):
    page_order: tuple[int, ...]
    output_path: Path | None = None
    operation: Literal[OperationType.REORDER_PAGES] = field(
        default=OperationType.REORDER_PAGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_page_sequence(self.page_order, "page_order")
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class InsertPagesOptions(_OptionsMapping):
    page_numbers: tuple[int, ...]
    insert_after_page: int
    output_path: Path | None = None
    operation: Literal[OperationType.INSERT_PDF_PAGES] = field(
        default=OperationType.INSERT_PDF_PAGES,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        _validate_page_sequence(self.page_numbers, "page_numbers")
        if (
            not _is_strict_int(self.insert_after_page)
            or self.insert_after_page < 0
            or self.insert_after_page > MAX_PAGE_NUMBER
        ):
            raise ValueError("insert_after_page must be a bounded positive or zero integer")
        _validate_optional_output_path(self.output_path)


@dataclass(frozen=True, eq=False)
class InsertBlankPageOptions(_OptionsMapping):
    width_mm: float
    height_mm: float
    insert_after_page: int
    output_path: Path | None = None
    operation: Literal[OperationType.INSERT_BLANK_PAGE] = field(
        default=OperationType.INSERT_BLANK_PAGE, init=False, repr=False
    )

    def __post_init__(self) -> None:
        object.__setattr__(self, "width_mm", validate_page_dimension_mm(self.width_mm, "width_mm"))
        object.__setattr__(
            self, "height_mm", validate_page_dimension_mm(self.height_mm, "height_mm")
        )
        if (
            not _is_strict_int(self.insert_after_page)
            or not 0 <= self.insert_after_page <= MAX_PAGE_NUMBER
        ):
            raise ValueError("insert_after_page must be a bounded positive or zero integer")
        _validate_optional_output_path(self.output_path)


CREATE_MAX_IMAGES = 100
CREATE_SHEET_SUFFIXES = (".xlsx", ".ods")
CREATE_SLIDE_SUFFIXES = (".pptx", ".odp")
CREATE_DOCUMENT_SUFFIXES = (
    ".txt",
    ".html",
    ".htm",
    ".odt",
    ".docx",
    *CREATE_SHEET_SUFFIXES,
    *CREATE_SLIDE_SUFFIXES,
)
CREATE_PAPER_SIZES = ("A4", "A5", "Letter")
CREATE_ORIENTATIONS = ("auto", "portrait", "landscape")


def create_pdf_sources_valid(paths: tuple[Path, ...]) -> bool:
    """One document or an ordered set of images. Decoding is worker-only."""
    if len(paths) == 1 and paths[0].suffix.lower() in CREATE_DOCUMENT_SUFFIXES:
        return True
    return 1 <= len(paths) <= CREATE_MAX_IMAGES and all(
        path.suffix.lower() in {".jpg", ".jpeg", ".png"} for path in paths
    )


@dataclass(frozen=True, eq=False)
class CreatePdfOptions(_OptionsMapping):
    output_path: Path
    paper_size: str = "A4"
    orientation: str = "auto"
    margin_mm: int = 10
    operation: Literal[OperationType.CREATE_PDF] = field(
        default=OperationType.CREATE_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path) or self.output_path.suffix.lower() != ".pdf":
            raise ValueError("creation requires a .pdf output Path")
        if self.paper_size not in CREATE_PAPER_SIZES or self.orientation not in CREATE_ORIENTATIONS:
            raise ValueError("unsupported paper size or orientation")
        if type(self.margin_mm) is not int or not 0 <= self.margin_mm <= 50:
            raise ValueError("margin must be 0 to 50 mm")


@dataclass(frozen=True, eq=False)
class ConversionOptions(_OptionsMapping):
    output_format: ConversionFormat
    page_numbers: tuple[int, ...]
    dpi: int = 150
    output_path: Path | None = None
    base_name: str = "page"
    keep_text: bool = False
    operation: Literal[OperationType.CONVERT_PDF] = field(
        default=OperationType.CONVERT_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_format, str) or self.output_format not in CONVERSION_FORMATS:
            raise ValueError("unsupported conversion format")
        if type(self.keep_text) is not bool or (
            self.keep_text and self.output_format not in {"pptx", "pdfa"}
        ):
            raise ValueError("unsupported conversion text layer")
        _validate_page_sequence(self.page_numbers, "page_numbers", unique=True)
        if len(self.page_numbers) > conversion_page_limit(self.output_format):
            raise ValueError("too many conversion pages")
        if type(self.dpi) is not int or self.dpi not in {72, 150, 300}:
            raise ValueError("unsupported image resolution")
        if self.output_format not in {"jpg", "png"}:
            if (
                not isinstance(self.output_path, Path)
                or self.output_path.suffix.lower() != self.output_suffix
            ):
                raise ValueError("conversion requires a matching output extension")
        elif self.output_path is not None:
            raise ValueError("image conversion uses the output directory")
        if (
            not isinstance(self.base_name, str)
            or not self.base_name
            or len(self.base_name.encode("utf-8")) > 180
            or self.base_name != self.base_name.strip()
            or re.search(r'[\x00-\x1f<>:"/\\|?*]', self.base_name)
        ):
            raise ValueError("invalid conversion base name")

    @property
    def output_suffix(self) -> str:
        return ".pdf" if self.output_format == "pdfa" else f".{self.output_format}"

    @property
    def output_names(self) -> tuple[str, ...]:
        if self.output_path is not None:
            return (self.output_path.name,)
        return tuple(
            f"{self.base_name}_page-{page}.{self.output_format}" for page in self.page_numbers
        )


@dataclass(frozen=True, eq=False)
class CompressionOptions(_OptionsMapping):
    output_path: Path
    profile: CompressionProfile = "lossless"
    jpeg_quality: int = JPEG_QUALITY_DEFAULT
    large_images_only: bool = False
    linearize: bool = False
    dpi: int | None = None
    operation: Literal[OperationType.COMPRESS_PDF] = field(
        default=OperationType.COMPRESS_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("compression requires an output Path")
        if not isinstance(self.profile, str) or self.profile not in COMPRESSION_PROFILES:
            raise ValueError("unsupported compression profile")
        if type(self.linearize) is not bool or type(self.large_images_only) is not bool:
            raise TypeError("compression switches must be boolean")
        if not _is_strict_int(self.jpeg_quality) or not (
            JPEG_QUALITY_MIN <= self.jpeg_quality <= JPEG_QUALITY_MAX
        ):
            raise ValueError("unsupported JPEG quality")
        if self.dpi is not None and (
            not _is_strict_int(self.dpi) or self.dpi not in IMAGE_RESOLUTIONS
        ):
            raise ValueError("unsupported image resolution")
        if self.profile in ("repair", "recover") and self.linearize:
            raise ValueError("index repair is a separate operation")
        if self.profile != "strong" and (
            self.jpeg_quality != JPEG_QUALITY_DEFAULT
            or self.large_images_only
            or self.dpi is not None
        ):
            raise ValueError("image settings require the strong profile")


@dataclass(frozen=True, eq=False)
class SignOptions(_OptionsMapping):
    """The PDF and selected PKCS#12 file are separate read-only sandbox inputs."""

    output_path: Path
    source_identity: tuple[int, ...]
    certificate_identity: tuple[int, ...]
    pades: bool = False
    visible_page: int = 0
    position: str = "bottom_right"
    operation: Literal[OperationType.SIGN_PDF] = field(
        default=OperationType.SIGN_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("signing requires an output Path")
        if type(self.pades) is not bool:
            raise TypeError("invalid signature profile")
        if (
            type(self.visible_page) is not int
            or not 0 <= self.visible_page <= 10_000_000
            or not isinstance(self.position, str)
            or self.position not in NUMBER_POSITIONS
            or (not self.visible_page and self.position != "bottom_right")
        ):
            raise ValueError("invalid signature placement")
        for identity in (self.source_identity, self.certificate_identity):
            if (
                not isinstance(identity, tuple)
                or len(identity) != 5
                or any(type(v) is not int or not 0 <= v < 2**64 for v in identity)
            ):
                raise ValueError("invalid signing input identity")


@dataclass(frozen=True, repr=False)
class SignatureCheck:
    """No free-form certificate fields (names, addresses, URLs) leave the worker."""

    status: str
    fingerprint: str = ""
    profile: str = ""
    algorithm: str = ""
    valid_from: str = ""
    valid_until: str = ""

    def __post_init__(self) -> None:
        if self.status not in (
            "intact",
            "outside_validity",
            "invalid",
            "missing",
            "partial",
            "unsupported",
            "multiple",
            "unavailable",
            "limit",
            "cancelled",
        ):
            raise ValueError("invalid verification status")
        if self.status in ("intact", "outside_validity"):
            if len(self.fingerprint) != 64 or any(
                c not in "0123456789abcdef" for c in self.fingerprint
            ):
                raise ValueError("invalid certificate fingerprint")
            if (
                self.profile not in {"cms", "cades", "pades"}
                or not re.fullmatch(
                    r"(?:RSA|EC) [1-9][0-9]{2,4} · SHA-(?:256|384|512)", self.algorithm
                )
                or not all(
                    re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", stamp)
                    for stamp in (self.valid_from, self.valid_until)
                )
            ):
                raise ValueError("invalid certificate report")
        elif any(
            (self.fingerprint, self.profile, self.algorithm, self.valid_from, self.valid_until)
        ):
            raise ValueError("unexpected certificate details")


@dataclass(frozen=True, eq=False)
class ProtectOptions(_OptionsMapping):
    output_path: Path
    replace_input: bool = False
    allow_print: bool = True
    allow_copy: bool = True
    allow_modify: bool = True
    operation: Literal[OperationType.PROTECT_PDF] = field(
        default=OperationType.PROTECT_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("protection requires an output Path")
        if any(
            type(flag) is not bool
            for flag in (self.replace_input, self.allow_print, self.allow_copy, self.allow_modify)
        ):
            raise TypeError("protection flags must be boolean")

    @property
    def restricted(self) -> bool:
        return not (self.allow_print and self.allow_copy and self.allow_modify)


@dataclass(frozen=True, eq=False)
class UnlockOptions(_OptionsMapping):
    output_path: Path
    replace_input: bool = False
    operation: Literal[OperationType.UNLOCK_PDF] = field(
        default=OperationType.UNLOCK_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("unlock requires an output Path")
        if type(self.replace_input) is not bool:
            raise TypeError("replace_input must be a boolean")


@dataclass(frozen=True, eq=False)
class FormOptions(_OptionsMapping):
    output_path: Path
    fields: tuple[FormField, ...] = field(repr=False)
    source_identity: tuple[int, ...]
    flatten: bool = False
    operation: Literal[OperationType.FILL_FORM] = field(
        default=OperationType.FILL_FORM, init=False, repr=False
    )

    def __post_init__(self) -> None:
        validate_fields(self.fields)
        if (
            not self.fields
            or empty_required(self.fields, flatten=self.flatten)
            or not isinstance(self.output_path, Path)
            or type(self.flatten) is not bool
            or not isinstance(self.source_identity, tuple)
            or len(self.source_identity) != 5
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid form options")


@dataclass(frozen=True, eq=False)
class RemoveMetadataOptions(_OptionsMapping):
    output_path: Path
    replace_input: bool = False
    # The default remains global Info/XMP removal.
    metadata_edits: tuple[str | None, ...] | None = field(default=None, repr=False)
    deep_clean: bool = False
    remove_attachments: bool = False
    source_identity: tuple[int, ...] = ()
    operation: Literal[OperationType.REMOVE_METADATA] = field(
        default=OperationType.REMOVE_METADATA, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("sharing requires an output Path")
        if type(self.replace_input) is not bool:
            raise TypeError("replace_input must be a boolean")
        if type(self.deep_clean) is not bool or type(self.remove_attachments) is not bool:
            raise TypeError("cleanup choices must be boolean")
        if self.deep_clean:
            if self.replace_input or self.metadata_edits is not None:
                raise ValueError("deep cleanup requires a separate, unedited copy")
            if (
                not isinstance(self.source_identity, tuple)
                or len(self.source_identity) != 5
                or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
            ):
                raise ValueError("deep cleanup requires an inspected source")
        elif self.remove_attachments or self.source_identity != ():
            raise ValueError("unexpected cleanup options")
        if self.metadata_edits is not None:
            if self.replace_input:
                raise ValueError("editing metadata always creates a copy")
            validate_metadata_edits(self.metadata_edits)


@dataclass(frozen=True, eq=False)
class CopyPdfOptions(_OptionsMapping):
    """An exact reader copy unless a new outline was explicitly requested."""

    output_path: Path
    source_identity: tuple[int, ...]
    bookmark_pages: tuple[int, ...] = ()
    operation: Literal[OperationType.COPY_PDF] = field(
        default=OperationType.COPY_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("copy requires an output Path")
        if (
            not isinstance(self.source_identity, tuple)
            or len(self.source_identity) != 5
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("copy requires a loaded source")
        if (
            not isinstance(self.bookmark_pages, tuple)
            or len(self.bookmark_pages) > 1000
            or any(type(p) is not int or not 1 <= p <= 10_000 for p in self.bookmark_pages)
            or tuple(sorted(set(self.bookmark_pages))) != self.bookmark_pages
        ):
            raise ValueError("invalid bookmarks")


@dataclass(frozen=True, eq=False)
class PhotocopyOptions(_OptionsMapping):
    output_path: Path
    replace_input: bool = False
    source_identity: tuple[int, ...] = ()
    operation: Literal[OperationType.PHOTOCOPY_PDF] = field(
        default=OperationType.PHOTOCOPY_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("sharing requires an output Path")
        if type(self.replace_input) is not bool:
            raise TypeError("replace_input must be a boolean")

        if (
            not isinstance(self.source_identity, tuple)
            or len(self.source_identity) not in {0, 5}
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid preview source identity")


# Debian/Ubuntu system models (tesseract-ocr-<code>); never bundled nor downloaded.
# Codes: `priveopdf.domain.ocr_languages`.
OCR_TESSDATA = Path("/usr/share/tesseract-ocr/5/tessdata")
# Local runtimes that no PriveoPDF package ships: the files each feature needs.
# The model is a public SHA-256 content address, not a credential.
OPTIONAL_COMPONENTS: Mapping[str, tuple[Path, ...]] = {
    "pdfa": (
        Path(sys.prefix) / "opt/archival/jre/bin/java",
        Path(sys.prefix) / "opt/archival/vera/bin/cli.jar",
    ),
    "ai": (
        Path(sys.prefix) / "opt/inference/llama-completion",
        Path("/usr/share/ollama/.ollama/models/blobs")
        / "sha256-c7ba7615f264a88de19b56663db267ca93af146e89aee704b062e981581015f0",  # pragma: allowlist secret  # noqa: E501
    ),
}


def component_installed(feature: str) -> bool:
    """The one rule that offers or hides an optional feature: its files are readable here."""
    return all(os.access(path, os.R_OK) for path in OPTIONAL_COMPONENTS[feature])


# Bounds of one OCR job: the document, then the scanned pages actually recognized
# (each rendered at 200 dpi, about 3.9 Mpx for A4; one page in memory at a time).
OCR_MAX_DOCUMENT_PAGES = 500
OCR_MAX_SCANNED_PAGES = 50
OCR_MAX_SCANNED_PIXELS = 200_000_000
# Recognition takes several seconds per page, twice that for a turned scan read
# both ways: 50 dense pages need far more than the default two minutes. The
# interface, the corpus and the versioned gate all apply this same delay.
OCR_TIMEOUT_SECONDS = 1800.0
# Tesseract uses at most two threads: CPU time stays within twice the wall time.
OCR_CPU_SECONDS = 3600
OCR_LOW_CONFIDENCE = 70
OCR_STATE_PREFIXES: tuple[str, ...] = (
    "ocr_pages_recognized_",
    "ocr_pages_text_present_",
    "ocr_pages_no_text_",
)


def ocr_quality(code: str, recognized: int) -> tuple[int, int] | None:
    """Validate aggregate confidence only. No text or page identifier crosses IPC."""
    match = re.fullmatch(r"ocr_quality_(0|[1-9][0-9]{0,3})_(0|[1-9][0-9]?)", code)
    if not match or not 1 <= recognized <= OCR_MAX_SCANNED_PAGES:
        return None
    total, weak = int(match[1]), int(match[2])
    other = recognized - weak
    if other < 0 or not other * OCR_LOW_CONFIDENCE <= total <= other * 100 + weak * (
        OCR_LOW_CONFIDENCE - 1
    ):
        return None
    return round(total / recognized), weak


@dataclass(frozen=True, eq=False)
class OcrOptions(_OptionsMapping):
    """Searchable copy of the scanned pages; pages that already carry text stay intact.

    ``page_numbers`` (OCR10) restricts recognition to those 1-based pages;
    empty means every scanned page. Pages left out stay exactly as they were.
    ``allow_unsigned_copy`` accepts a digitally signed source: the copy is
    produced without its signatures, which the operation would invalidate.
    """

    output_path: Path
    languages: tuple[str, ...] = ("eng",)
    page_numbers: tuple[int, ...] = ()
    allow_unsigned_copy: bool = False
    report_quality: bool = False
    operation: Literal[OperationType.OCR_PDF] = field(
        default=OperationType.OCR_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("OCR requires an output Path")
        if type(self.report_quality) is not bool:
            raise TypeError("report_quality must be a bool")
        if not isinstance(self.page_numbers, tuple):
            raise TypeError("page_numbers must be a tuple")
        if type(self.allow_unsigned_copy) is not bool:
            raise TypeError("allow_unsigned_copy must be a bool")
        if self.page_numbers:
            _validate_page_sequence(self.page_numbers, "page_numbers", unique=True)
            if len(self.page_numbers) > OCR_MAX_DOCUMENT_PAGES:
                raise ValueError("page_numbers exceeds the OCR document bound")
        if not isinstance(self.languages, tuple):
            raise TypeError("languages must be a tuple")
        validate_ocr_languages(self.languages)


# One redaction job: areas in page units (PDF points of the displayed page,
# origin top-left), at most this many; the photocopy bounds (pages, pixels) apply.
REDACTION_MAX_AREAS = 500
# 500 A4 pages took 85 s, checks included, on a fast computer.
REDACTION_TIMEOUT_SECONDS = 600
REDACTION_MAX_COORDINATE = 14_400.0
type RedactionAreaTuple = tuple[int, float, float, float, float]

# Delay and CPU time of the operations that need more than the default ones: the
# same for their page, the batch queue and the corpus.
LONG_JOB_BUDGETS = {
    OperationType.CONVERT_PDF: (CONVERSION_TIMEOUT_SECONDS, CONVERSION_TIMEOUT_SECONDS),
    OperationType.OCR_PDF: (int(OCR_TIMEOUT_SECONDS), OCR_CPU_SECONDS),
    OperationType.REDACT_PDF: (REDACTION_TIMEOUT_SECONDS, REDACTION_TIMEOUT_SECONDS),
}


WATERMARK_MAX_TEXT = 120
WATERMARK_LAYOUTS: tuple[str, ...] = ("diagonal", "tiled", "numbers")
NUMBER_POSITIONS = (
    "bottom_center",
    "bottom_left",
    "bottom_right",
    "top_center",
    "top_left",
    "top_right",
)
MAX_FIRST_NUMBER = 99_999
WATERMARK_STRENGTHS: tuple[str, ...] = ("light", "medium", "strong")


def validate_watermark_text(text: object) -> str:
    """The visible text: 1 to 120 printable Latin-1 (cp1252) characters.

    Returns the text as written: a no-break space (pasted from an office
    document) becomes a space and a soft hyphen is dropped, two invisible
    characters the PDF engine would not find again (review of B6).
    """
    if not isinstance(text, str):
        raise ValueError("watermark text must be a string")
    text = text.replace("\u00a0", " ").replace("\u00ad", "")
    if not text.strip() or len(text) > WATERMARK_MAX_TEXT:
        raise ValueError("watermark text must be 1 to 120 characters")
    try:
        encoded = text.encode("cp1252")
    except UnicodeEncodeError:
        raise ValueError("watermark text must use Latin-1 characters") from None
    if any(code < 32 or code == 127 for code in encoded):
        raise ValueError("watermark text must be printable")
    return text


def validate_watermark(
    text: str, layout: str, strength: str, position: str, first_number: int, show_total: bool
) -> None:
    if layout not in WATERMARK_LAYOUTS or strength not in WATERMARK_STRENGTHS:
        raise ValueError("watermark layout or strength unknown")
    if position not in NUMBER_POSITIONS or type(show_total) is not bool:
        raise ValueError("invalid page number settings")
    if type(first_number) is not int or not 1 <= first_number <= MAX_FIRST_NUMBER:
        raise ValueError("invalid first number")
    if layout == "numbers":
        if text != "":
            raise ValueError("page numbering generates its own text")
    else:
        validate_watermark_text(text)
        if position != NUMBER_POSITIONS[0] or first_number != 1 or show_total:
            raise ValueError("page numbers require the numbering layout")


@dataclass(frozen=True, eq=False)
class EditOptions(_OptionsMapping):
    output_path: Path
    marks: tuple[Mark, ...] | None = field(default=None, repr=False)
    source_identity: tuple[int, ...] = ()
    flatten: bool = False
    text_change: TextChange | None = field(default=None, repr=False)
    continuation_pages: int | None = None
    operation: Literal[OperationType.EDIT_PDF] = field(
        default=OperationType.EDIT_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if self.continuation_pages is not None and (
            type(self.continuation_pages) is not int
            or not 1 <= self.continuation_pages <= 1000
            or not self.source_identity
            or not self.marks
        ):
            raise ValueError("invalid continuation pages")
        if self.marks is not None:
            marks = check_marks(self.marks)
            if any(m.origin is not None for m in marks) and not self.source_identity:
                raise ValueError("original annotations require a loaded source")
        elif self.text_change is None or self.flatten:
            raise ValueError("annotations required for an empty or flattened edit")
        if self.text_change is not None and (
            not isinstance(self.text_change, TextChange) or not self.source_identity
        ):
            raise ValueError("text correction requires a loaded source")
        if type(self.flatten) is not bool:
            raise ValueError("invalid flatten option")
        if not isinstance(self.output_path, Path) or (
            not isinstance(self.source_identity, tuple)
            or len(self.source_identity) not in {0, 5}
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid editor output or identity")


@dataclass(frozen=True, eq=False)
class WatermarkOptions(_OptionsMapping):
    """Traceability watermark (SEC13): a visible text drawn into the content of
    every page, verified after export. ``allow_unsigned_copy``: see `OcrOptions`."""

    output_path: Path
    text: str = ""
    layout: str = "diagonal"
    strength: str = "medium"
    source_identity: tuple[int, ...] = ()
    allow_unsigned_copy: bool = False
    position: str = NUMBER_POSITIONS[0]
    first_number: int = 1
    show_total: bool = False
    operation: Literal[OperationType.WATERMARK_PDF] = field(
        default=OperationType.WATERMARK_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("watermark requires an output Path")
        if type(self.allow_unsigned_copy) is not bool:
            raise TypeError("allow_unsigned_copy must be a bool")
        validate_watermark(
            self.text, self.layout, self.strength, self.position, self.first_number, self.show_total
        )
        if (
            not isinstance(self.source_identity, tuple)
            or len(self.source_identity) not in {0, 5}
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid preview source identity")


@dataclass(frozen=True, eq=False)
class RedactOptions(_OptionsMapping):
    """Destructive redaction (SEC05): every page becomes pixels, the areas become
    black, and the result is verified independently (SEC06).

    ``areas`` holds ``(page_index, x, y, width, height)`` with a 0-based page
    index and page units of the displayed page. ``allow_unsigned_copy``: see
    `OcrOptions`.
    """

    output_path: Path
    areas: tuple[RedactionAreaTuple, ...] = ()
    source_identity: tuple[int, ...] = ()
    allow_unsigned_copy: bool = False
    operation: Literal[OperationType.REDACT_PDF] = field(
        default=OperationType.REDACT_PDF, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if not isinstance(self.output_path, Path):
            raise TypeError("redaction requires an output Path")
        if type(self.allow_unsigned_copy) is not bool:
            raise TypeError("allow_unsigned_copy must be a bool")
        if not isinstance(self.areas, tuple) or not 1 <= len(self.areas) <= REDACTION_MAX_AREAS:
            raise ValueError("redaction requires 1 to 500 areas")
        for area in self.areas:
            validate_redaction_area(area)
        if (
            not isinstance(self.source_identity, tuple)
            or len(self.source_identity) not in {0, 5}
            or any(type(v) is not int or not 0 <= v < 2**64 for v in self.source_identity)
        ):
            raise ValueError("invalid preview source identity")


def validate_redaction_area(area: object) -> RedactionAreaTuple:
    if not isinstance(area, tuple) or len(area) != 5:
        raise ValueError("a redaction area is (page, x, y, width, height)")
    page, x, y, width, height = area
    if type(page) is not int or not 0 <= page < 10_000:
        raise ValueError("redaction area page out of range")
    for value in (x, y, width, height):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError("redaction area coordinates must be finite numbers")
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        raise ValueError("redaction area must have a positive size inside the page")
    if x + width > REDACTION_MAX_COORDINATE or y + height > REDACTION_MAX_COORDINATE:
        raise ValueError("redaction area beyond the largest page")
    return (page, float(x), float(y), float(width), float(height))


SHARE_OPERATIONS = frozenset({OperationType.REMOVE_METADATA, OperationType.PHOTOCOPY_PDF})
PASSWORD_OPERATIONS = frozenset({OperationType.PROTECT_PDF, OperationType.UNLOCK_PDF})
SECRET_OPERATIONS = PASSWORD_OPERATIONS | {OperationType.SIGN_PDF}
STAGED_OUTPUT_OPERATIONS = (
    SECRET_OPERATIONS
    | SHARE_OPERATIONS
    | {
        OperationType.FILL_FORM,
        OperationType.COMPRESS_PDF,
        OperationType.OCR_PDF,
        OperationType.REDACT_PDF,
        OperationType.EDIT_PDF,
        OperationType.WATERMARK_PDF,
    }
)
# Jobs that render pages with the PDF engine inside the worker: they run under
# the memory scope of the photocopy.
RENDERING_OPERATIONS = frozenset(
    {
        OperationType.CONVERT_PDF,
        OperationType.PHOTOCOPY_PDF,
        OperationType.OCR_PDF,
        OperationType.REDACT_PDF,
        OperationType.WATERMARK_PDF,
    }
)


_SASLPREP_PROHIBITED = (
    stringprep.in_table_a1,
    stringprep.in_table_c21_c22,
    stringprep.in_table_c3,
    stringprep.in_table_c4,
    stringprep.in_table_c5,
    stringprep.in_table_c6,
    stringprep.in_table_c7,
    stringprep.in_table_c8,
    stringprep.in_table_c9,
)


def validate_pdf_password(password: object) -> str:
    """Validate without normalizing or ever echoing the secret in an error."""
    if not isinstance(password, str):
        raise TypeError("password must be a string")
    try:
        length = len(password.encode("utf-8"))
    except UnicodeError:
        raise ValueError("password must be valid UTF-8") from None
    if not 1 <= length <= 127 or any(char in password for char in ("\x00", "\r", "\n")):
        raise ValueError("password must contain 1 to 127 UTF-8 bytes without NUL or newlines")
    return password


def normalized_pdf_password(password: str) -> str:
    """The password as a strict AES-256 reader or writer turns it (SASLprep, RFC 4013).

    Common readers use it as typed: a password that is changed cannot open everywhere.
    """
    mapped = "".join(
        " " if stringprep.in_table_c12(char) else char
        for char in password
        if not stringprep.in_table_b1(char)
    )
    return unicodedata.ucd_3_2_0.normalize("NFKC", mapped)


def portable_pdf_password(password: str) -> bool:
    """False when a strict AES-256 reader would change or refuse the typed password.

    RFC 4013 refuses controls, private or invisible marks, characters newer than
    Unicode 3.2 (emoji) and right-to-left text mixed with Latin or not at both ends.
    """
    if normalized_pdf_password(password) != password or any(
        prohibited(char) for char in password for prohibited in _SASLPREP_PROHIBITED
    ):
        return False
    right_to_left = [stringprep.in_table_d1(char) for char in password]
    return not any(right_to_left) or (
        right_to_left[0]
        and right_to_left[-1]
        and not any(stringprep.in_table_d2(char) for char in password)
    )


@dataclass(frozen=True)
class CompressionMetrics:
    source_bytes: int
    candidate_bytes: int
    linearized: bool = False
    repaired: bool = False

    def __post_init__(self) -> None:
        if type(self.linearized) is not bool or type(self.repaired) is not bool:
            raise TypeError("output flags must be boolean")
        if self.linearized and self.repaired:
            raise ValueError("index repair and web export cannot be combined")
        for value in (self.source_bytes, self.candidate_bytes):
            if not _is_strict_int(value) or not 0 < value <= 64 * 1024**3:
                raise ValueError("compression sizes must be bounded positive integers")

    @property
    def reduction_percent(self) -> float:
        return 100.0 * (self.source_bytes - self.candidate_bytes) / self.source_bytes


type OperationOptions = (
    CreatePdfOptions
    | ConversionOptions
    | FormOptions
    | RemoveMetadataOptions
    | PhotocopyOptions
    | CopyPdfOptions
    | OcrOptions
    | EditOptions
    | RedactOptions
    | WatermarkOptions
    | CompressionOptions
    | SignOptions
    | ProtectOptions
    | UnlockOptions
    | MergeOptions
    | ExtractOptions
    | RemoveOptions
    | SplitOptions
    | RotateOptions
    | ReorderOptions
    | InsertPagesOptions
    | InsertBlankPageOptions
)
type JobOptions = OperationOptions | Mapping[str, object]

_OPTION_TYPES: Mapping[OperationType, type[_OptionsMapping]] = {
    OperationType.CREATE_PDF: CreatePdfOptions,
    OperationType.CONVERT_PDF: ConversionOptions,
    OperationType.FILL_FORM: FormOptions,
    OperationType.REMOVE_METADATA: RemoveMetadataOptions,
    OperationType.COPY_PDF: CopyPdfOptions,
    OperationType.PHOTOCOPY_PDF: PhotocopyOptions,
    OperationType.OCR_PDF: OcrOptions,
    OperationType.EDIT_PDF: EditOptions,
    OperationType.REDACT_PDF: RedactOptions,
    OperationType.WATERMARK_PDF: WatermarkOptions,
    OperationType.SIGN_PDF: SignOptions,
    OperationType.PROTECT_PDF: ProtectOptions,
    OperationType.UNLOCK_PDF: UnlockOptions,
    OperationType.COMPRESS_PDF: CompressionOptions,
    OperationType.MERGE_PDFS: MergeOptions,
    OperationType.EXTRACT_PAGES: ExtractOptions,
    OperationType.REMOVE_PAGES: RemoveOptions,
    OperationType.SPLIT_BY_RANGES: SplitOptions,
    OperationType.ROTATE_PAGES: RotateOptions,
    OperationType.REORDER_PAGES: ReorderOptions,
    OperationType.INSERT_PDF_PAGES: InsertPagesOptions,
    OperationType.INSERT_BLANK_PAGE: InsertBlankPageOptions,
}
_OPTION_KEYS: Mapping[OperationType, frozenset[str]] = {
    OperationType.CREATE_PDF: frozenset({"output_path", "paper_size", "orientation", "margin_mm"}),
    OperationType.CONVERT_PDF: frozenset(
        {"output_format", "page_numbers", "dpi", "output_path", "base_name", "keep_text"}
    ),
    OperationType.FILL_FORM: frozenset({"output_path", "source_identity", "fields", "flatten"}),
    OperationType.REMOVE_METADATA: frozenset(
        {
            "output_path",
            "replace_input",
            "metadata_edits",
            "deep_clean",
            "remove_attachments",
            "source_identity",
        }
    ),
    OperationType.COPY_PDF: frozenset({"output_path", "source_identity", "bookmark_pages"}),
    OperationType.PHOTOCOPY_PDF: frozenset({"output_path", "replace_input", "source_identity"}),
    OperationType.OCR_PDF: frozenset(
        {"output_path", "languages", "page_numbers", "allow_unsigned_copy", "report_quality"}
    ),
    OperationType.EDIT_PDF: frozenset(
        {"output_path", "marks", "flatten", "source_identity", "text_change", "continuation_pages"}
    ),
    OperationType.REDACT_PDF: frozenset(
        {"output_path", "areas", "source_identity", "allow_unsigned_copy"}
    ),
    OperationType.WATERMARK_PDF: frozenset(
        {
            "output_path",
            "text",
            "layout",
            "strength",
            "source_identity",
            "allow_unsigned_copy",
            "position",
            "first_number",
            "show_total",
        }
    ),
    OperationType.SIGN_PDF: frozenset(
        {
            "output_path",
            "source_identity",
            "certificate_identity",
            "pades",
            "visible_page",
            "position",
        }
    ),
    OperationType.PROTECT_PDF: frozenset(
        {"output_path", "replace_input", "allow_print", "allow_copy", "allow_modify"}
    ),
    OperationType.UNLOCK_PDF: frozenset({"output_path", "replace_input"}),
    OperationType.COMPRESS_PDF: frozenset(
        {"output_path", "profile", "jpeg_quality", "large_images_only", "linearize", "dpi"}
    ),
    OperationType.MERGE_PDFS: frozenset({"output_path"}),
    OperationType.EXTRACT_PAGES: frozenset({"output_path", "page_numbers"}),
    OperationType.REMOVE_PAGES: frozenset({"output_path", "page_numbers"}),
    OperationType.SPLIT_BY_RANGES: frozenset({"ranges", "page_groups", "base_name"}),
    OperationType.ROTATE_PAGES: frozenset(
        {"output_path", "page_numbers", "angle", "crop_margins", "source_identity"}
    ),
    OperationType.REORDER_PAGES: frozenset({"output_path", "page_order"}),
    OperationType.INSERT_PDF_PAGES: frozenset({"output_path", "page_numbers", "insert_after_page"}),
    OperationType.INSERT_BLANK_PAGE: frozenset(
        {"output_path", "width_mm", "height_mm", "insert_after_page"}
    ),
}


def allowed_option_keys(operation: OperationType) -> frozenset[str]:
    try:
        return _OPTION_KEYS[operation]
    except KeyError:
        raise ValueError("unsupported operation") from None


def coerce_operation_options(
    operation: OperationType,
    options: JobOptions | None,
) -> OperationOptions:
    expected_type = _OPTION_TYPES[operation]
    if isinstance(options, _OptionsMapping):
        if type(options) is not expected_type:
            raise ValueError("operation and options type do not match")
        return cast(OperationOptions, options)
    if options is None:
        values: dict[str, object] = {}
    elif isinstance(options, Mapping):
        if not all(isinstance(key, str) for key in options):
            raise TypeError("options keys must be strings")
        values = dict(options)
    else:
        raise TypeError("options must be an operation options object or mapping")

    if not set(values).issubset(allowed_option_keys(operation)):
        raise ValueError("options contain unsupported keys")
    if operation is OperationType.CREATE_PDF:
        return CreatePdfOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            paper_size=cast(str, values.get("paper_size", "A4")),
            orientation=cast(str, values.get("orientation", "auto")),
            margin_mm=cast(int, values.get("margin_mm", 10)),
        )
    if operation is OperationType.CONVERT_PDF:
        return ConversionOptions(
            output_format=cast(ConversionFormat, _required_option(values, "output_format")),
            page_numbers=cast(tuple[int, ...], _required_option(values, "page_numbers")),
            dpi=cast(int, values.get("dpi", 150)),
            output_path=cast(Path | None, values.get("output_path")),
            base_name=cast(str, values.get("base_name", "page")),
            keep_text=cast(bool, values.get("keep_text", False)),
        )
    if operation is OperationType.FILL_FORM:
        return FormOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            fields=cast(tuple[FormField, ...], _required_option(values, "fields")),
            source_identity=cast(tuple[int, ...], _required_option(values, "source_identity")),
            flatten=cast(bool, values.get("flatten", False)),
        )
    if operation is OperationType.REMOVE_METADATA:
        return RemoveMetadataOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            replace_input=cast(bool, values.get("replace_input", False)),
            deep_clean=cast(bool, values.get("deep_clean", False)),
            remove_attachments=cast(bool, values.get("remove_attachments", False)),
            source_identity=cast(tuple[int, ...], values.get("source_identity", ())),
            metadata_edits=validate_metadata_edits(values["metadata_edits"])
            if "metadata_edits" in values
            else None,
        )
    if operation is OperationType.COPY_PDF:
        return CopyPdfOptions(
            bookmark_pages=cast(tuple[int, ...], values.get("bookmark_pages", ())),
            output_path=cast(Path, _required_option(values, "output_path")),
            source_identity=cast(tuple[int, ...], _required_option(values, "source_identity")),
        )
    if operation is OperationType.PHOTOCOPY_PDF:
        return PhotocopyOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            replace_input=cast(bool, values.get("replace_input", False)),
            source_identity=cast(tuple[int, ...], values.get("source_identity", ())),
        )
    if operation is OperationType.OCR_PDF:
        return OcrOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            languages=cast(tuple[str, ...], values.get("languages", ("eng",))),
            report_quality=cast(bool, values.get("report_quality", False)),
            page_numbers=cast(tuple[int, ...], values.get("page_numbers", ())),
            allow_unsigned_copy=cast(bool, values.get("allow_unsigned_copy", False)),
        )
    if operation is OperationType.EDIT_PDF:
        return EditOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            marks=check_marks(values["marks"]) if "marks" in values else None,
            continuation_pages=cast(int | None, values.get("continuation_pages")),
            text_change=cast(TextChange | None, values.get("text_change")),
            flatten=cast(bool, values.get("flatten", False)),
            source_identity=cast(tuple[int, ...], values.get("source_identity", ())),
        )
    if operation is OperationType.REDACT_PDF:
        return RedactOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            areas=cast(tuple[RedactionAreaTuple, ...], values.get("areas", ())),
            source_identity=cast(tuple[int, ...], values.get("source_identity", ())),
            allow_unsigned_copy=cast(bool, values.get("allow_unsigned_copy", False)),
        )
    if operation is OperationType.WATERMARK_PDF:
        return WatermarkOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            text=cast(str, values.get("text", "")),
            layout=cast(str, values.get("layout", "diagonal")),
            strength=cast(str, values.get("strength", "medium")),
            position=cast(str, values.get("position", NUMBER_POSITIONS[0])),
            first_number=cast(int, values.get("first_number", 1)),
            show_total=cast(bool, values.get("show_total", False)),
            source_identity=cast(tuple[int, ...], values.get("source_identity", ())),
            allow_unsigned_copy=cast(bool, values.get("allow_unsigned_copy", False)),
        )
    if operation is OperationType.SIGN_PDF:
        return SignOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            source_identity=cast(tuple[int, ...], _required_option(values, "source_identity")),
            pades=cast(bool, values.get("pades", False)),
            visible_page=cast(int, values.get("visible_page", 0)),
            position=cast(str, values.get("position", "bottom_right")),
            certificate_identity=cast(
                tuple[int, ...], _required_option(values, "certificate_identity")
            ),
        )
    if operation is OperationType.PROTECT_PDF:
        return ProtectOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            replace_input=cast(bool, values.get("replace_input", False)),
            allow_print=cast(bool, values.get("allow_print", True)),
            allow_copy=cast(bool, values.get("allow_copy", True)),
            allow_modify=cast(bool, values.get("allow_modify", True)),
        )
    if operation is OperationType.UNLOCK_PDF:
        return UnlockOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            replace_input=cast(bool, values.get("replace_input", False)),
        )
    if operation is OperationType.COMPRESS_PDF:
        return CompressionOptions(
            output_path=cast(Path, _required_option(values, "output_path")),
            profile=cast(CompressionProfile, values.get("profile", "lossless")),
            jpeg_quality=cast(int, values.get("jpeg_quality", JPEG_QUALITY_DEFAULT)),
            large_images_only=cast(bool, values.get("large_images_only", False)),
            linearize=cast(bool, values.get("linearize", False)),
            dpi=cast(int | None, values.get("dpi")),
        )
    if operation is OperationType.MERGE_PDFS:
        return MergeOptions(output_path=cast(Path | None, values.get("output_path")))
    if operation is OperationType.EXTRACT_PAGES:
        return ExtractOptions(
            page_numbers=cast(tuple[int, ...], _required_option(values, "page_numbers")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    if operation is OperationType.REMOVE_PAGES:
        return RemoveOptions(
            page_numbers=cast(tuple[int, ...], _required_option(values, "page_numbers")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    if operation is OperationType.SPLIT_BY_RANGES:
        return SplitOptions(
            ranges=cast(tuple[PageRange, ...] | None, values.get("ranges")),
            page_groups=cast(tuple[tuple[int, ...], ...] | None, values.get("page_groups")),
            base_name=cast(str | None, values.get("base_name")),
        )
    if operation is OperationType.ROTATE_PAGES:
        return RotateOptions(
            page_numbers=cast(tuple[int, ...], _required_option(values, "page_numbers")),
            angle=cast(int, _required_option(values, "angle")),
            crop_margins=cast(CropMargins | None, values.get("crop_margins")),
            source_identity=cast(tuple[int, ...] | None, values.get("source_identity")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    if operation is OperationType.REORDER_PAGES:
        return ReorderOptions(
            page_order=cast(tuple[int, ...], _required_option(values, "page_order")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    if operation is OperationType.INSERT_PDF_PAGES:
        return InsertPagesOptions(
            page_numbers=cast(tuple[int, ...], _required_option(values, "page_numbers")),
            insert_after_page=cast(int, _required_option(values, "insert_after_page")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    if operation is OperationType.INSERT_BLANK_PAGE:
        return InsertBlankPageOptions(
            width_mm=cast(float, _required_option(values, "width_mm")),
            height_mm=cast(float, _required_option(values, "height_mm")),
            insert_after_page=cast(int, _required_option(values, "insert_after_page")),
            output_path=cast(Path | None, values.get("output_path")),
        )
    raise ValueError("unsupported operation")


@dataclass(frozen=True, init=False)
class JobRequest:
    operation: OperationType
    input_files: tuple[Path, ...]
    output_dir: Path
    options: OperationOptions
    naming_strategy: NamingStrategy
    job_id: str
    password: str | None = field(default=None, repr=False, compare=False)
    owner_password: str | None = field(default=None, repr=False, compare=False)

    def __init__(
        self,
        operation: OperationType,
        input_files: tuple[Path, ...],
        output_dir: Path,
        options: JobOptions | None = None,
        naming_strategy: NamingStrategy = "explicit",
        job_id: str = "",
        password: str | None = None,
        owner_password: str | None = None,
    ) -> None:
        if not isinstance(operation, OperationType):
            raise TypeError("operation must be an OperationType")
        if not isinstance(input_files, tuple):
            raise TypeError("input_files must be a tuple of Path")
        if not all(isinstance(path, Path) for path in input_files):
            raise TypeError("input_files must contain only Path values")
        if not isinstance(output_dir, Path):
            raise TypeError("output_dir must be a Path")
        if not isinstance(naming_strategy, str):
            raise TypeError("naming_strategy must be a string")
        if naming_strategy != "explicit":
            raise ValueError("naming_strategy must be explicit")
        if not isinstance(job_id, str):
            raise TypeError("job_id must be a string")
        if job_id and not job_id.strip():
            raise ValueError("job_id must be empty or a non-empty string")
        if operation in SECRET_OPERATIONS:
            validate_pdf_password(password)
        elif password is not None:
            raise ValueError("password is only allowed for password operations")
        _validate_input_arity(operation, input_files)
        object.__setattr__(self, "operation", operation)
        object.__setattr__(self, "input_files", input_files)
        object.__setattr__(self, "output_dir", output_dir)
        checked = coerce_operation_options(operation, options)
        if isinstance(checked, ProtectOptions) and checked.restricted:
            validate_pdf_password(owner_password)
            if owner_password == password:
                raise ValueError("permissions require distinct opening and owner passwords")
        elif owner_password is not None:
            raise ValueError("unexpected owner password")
        object.__setattr__(self, "options", checked)
        object.__setattr__(self, "naming_strategy", naming_strategy)
        object.__setattr__(self, "job_id", job_id)
        object.__setattr__(self, "password", password)
        object.__setattr__(self, "owner_password", owner_password)

    def require_options[T: _OptionsMapping](self, option_type: type[T]) -> T:
        if not isinstance(self.options, option_type):
            raise TypeError("job options do not match the requested operation")
        return self.options


def _required_option(options: Mapping[str, object], key: str) -> object:
    try:
        return options[key]
    except KeyError:
        raise ValueError("operation options are incomplete") from None


def _validate_input_arity(operation: OperationType, input_files: tuple[Path, ...]) -> None:
    if operation is OperationType.SIGN_PDF:
        if (
            len(input_files) != 2
            or input_files[0].suffix.lower() != ".pdf"
            or input_files[1].suffix.lower() not in {".p12", ".pfx"}
        ):
            raise ValueError("signing requires one PDF and a PKCS#12 file")
        return
    if operation is OperationType.CREATE_PDF:
        if not create_pdf_sources_valid(input_files):
            raise ValueError("creation requires one text document or up to 100 JPEG or PNG files")
        return
    if operation is OperationType.MERGE_PDFS:
        if len(input_files) < 2:
            raise ValueError("merge requires at least two input files")
        return
    if operation is OperationType.INSERT_PDF_PAGES:
        if len(input_files) != 2:
            raise ValueError("insert pages requires exactly two input files")
        if input_files[0].resolve(strict=False) == input_files[1].resolve(strict=False):
            raise ValueError("insert pages requires two different input files")
        return
    if operation is OperationType.INSERT_BLANK_PAGE:
        if len(input_files) != 1:
            raise ValueError("insert blank page requires exactly one input file")
        return
    if len(input_files) != 1:
        raise ValueError("operation requires exactly one input file")


def _validate_optional_output_path(output_path: Path | None) -> None:
    if output_path is not None and not isinstance(output_path, Path):
        raise TypeError("output_path must be a Path or None")


def _validate_page_sequence(
    page_numbers: tuple[int, ...],
    field_name: str,
    *,
    unique: bool = False,
) -> None:
    if not isinstance(page_numbers, tuple):
        raise TypeError(f"{field_name} must be a tuple")
    if not page_numbers or len(page_numbers) > MAX_OPTION_SEQUENCE_ITEMS:
        raise ValueError(f"{field_name} must be a bounded non-empty tuple")
    if any(
        not _is_strict_int(page_number) or page_number < 1 or page_number > MAX_PAGE_NUMBER
        for page_number in page_numbers
    ):
        raise ValueError(f"{field_name} must contain bounded positive integers")
    if unique and len(set(page_numbers)) != len(page_numbers):
        raise ValueError(f"{field_name} must not contain duplicates")


def _validate_page_ranges(page_ranges: tuple[PageRange, ...]) -> None:
    if not isinstance(page_ranges, tuple):
        raise TypeError("ranges must be a tuple")
    if not page_ranges or len(page_ranges) > MAX_OPTION_SEQUENCE_ITEMS:
        raise ValueError("ranges must be a bounded non-empty tuple")
    total_pages = 0
    for page_range in page_ranges:
        if not isinstance(page_range, PageRange):
            raise TypeError("ranges must contain PageRange values")
        if page_range.start > MAX_PAGE_NUMBER or page_range.end > MAX_PAGE_NUMBER:
            raise ValueError("range bounds must be bounded positive integers")
        expected_count = page_range.end - page_range.start + 1
        if len(page_range.pages) != expected_count or any(
            page_number != page_range.start + index
            for index, page_number in enumerate(page_range.pages)
        ):
            raise ValueError("range pages must match their declared bounds")
        total_pages += len(page_range.pages)
        if total_pages > MAX_OPTION_SEQUENCE_ITEMS:
            raise ValueError("ranges contain too many page numbers")


def _validate_page_groups(page_groups: tuple[tuple[int, ...], ...]) -> None:
    if not isinstance(page_groups, tuple):
        raise TypeError("page_groups must be a tuple")
    if not page_groups or len(page_groups) > MAX_OPTION_SEQUENCE_ITEMS:
        raise ValueError("page_groups must be a bounded non-empty tuple")
    total_pages = 0
    for page_group in page_groups:
        _validate_page_sequence(page_group, "page_group")
        total_pages += len(page_group)
        if total_pages > MAX_OPTION_SEQUENCE_ITEMS:
            raise ValueError("page_groups contain too many page numbers")


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class JobResult:
    success: bool
    output_files: tuple[Path, ...]
    warnings: tuple[str, ...]
    user_message: str
    technical_detail: str = ""
    duration_ms: int = 0
    compression: CompressionMetrics | None = None
    # Ephemeral local preview data. Never accepted from a subprocess or persisted.
    output_stamps: tuple[tuple[int, ...], ...] = field(default=(), repr=False, compare=False)
    source_pages: tuple[tuple[int, ...], ...] = field(default=(), repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.success, bool):
            raise TypeError("success must be a bool")
        if not isinstance(self.output_files, tuple):
            raise TypeError("output_files must be a tuple of Path")
        if not all(isinstance(path, Path) for path in self.output_files):
            raise TypeError("output_files must contain only Path values")
        if not isinstance(self.warnings, tuple):
            raise TypeError("warnings must be a tuple")
        if not all(isinstance(warning, str) for warning in self.warnings):
            raise TypeError("warnings must contain only strings")
        if any(not warning.strip() for warning in self.warnings):
            raise ValueError("warnings must contain only non-empty strings")
        if not isinstance(self.user_message, str) or not self.user_message.strip():
            raise ValueError("user_message must be a non-empty string")
        if not isinstance(self.technical_detail, str):
            raise TypeError("technical_detail must be a string")
        if (
            not isinstance(self.duration_ms, int)
            or isinstance(self.duration_ms, bool)
            or self.duration_ms < 0
        ):
            raise ValueError("duration_ms must be a positive or zero integer")
        if self.success and not self.output_files:
            raise ValueError("successful results must declare output files")
        if not self.success and self.output_files:
            raise ValueError("failed results must not expose output files")
        if self.compression is not None:
            if not isinstance(self.compression, CompressionMetrics):
                raise TypeError("compression must contain typed metrics")
            has_gain = self.compression.candidate_bytes < self.compression.source_bytes
            verified_copy = self.compression.linearized or self.compression.repaired
            if verified_copy and not self.success:
                raise ValueError("only a verified output can be marked linearized or repaired")
            if self.success and (len(self.output_files) != 1 or not (has_gain or verified_copy)):
                raise ValueError("compression requires one smaller, linearized or repaired output")
            if self.technical_detail == "compression_no_gain" and has_gain:
                raise ValueError("no-gain result cannot declare a reduction")
        if self.technical_detail == "compression_no_gain" and (
            self.success or self.compression is None
        ):
            raise ValueError("no-gain result requires failure status and metrics")
        object.__setattr__(
            self,
            "technical_detail",
            _sanitize_technical_detail(self.technical_detail),
        )


_UNIX_ABSOLUTE_PATH_RE = re.compile(r"(?<![\w.-])/(?:[^\s:/]+/)*[^\s:/]+")
_WINDOWS_ABSOLUTE_PATH_RE = re.compile(r"(?<![\w.-])[A-Za-z]:\\[^\s]+")
_SECRET_DETAIL_RE = re.compile(
    r"(?i)\b(owner_password|password|passphrase|pwd|mot de passe)\s*[:=]\s*[^\s;]+"
)


def _sanitize_technical_detail(detail: str) -> str:
    sanitized = _UNIX_ABSOLUTE_PATH_RE.sub("[path]", detail)
    sanitized = _WINDOWS_ABSOLUTE_PATH_RE.sub("[path]", sanitized)
    return _SECRET_DETAIL_RE.sub(r"\1=[redacted]", sanitized)
