"""Resolution limits for simple directly placed page images in the isolated worker."""

from __future__ import annotations

import copy
import io
import math

import pikepdf
from pikepdf.models.ctm import get_objects_with_ctm
from PIL import Image

from priveopdf.domain.errors import PdfStructureTooComplexError
from priveopdf.domain.jobs import CompressionOptions
from priveopdf.engine.pdf_compression import page_resources

# Do not rewrite images with masks, custom colour decoding, metadata, or external data.
_SIMPLE_IMAGE_KEYS = frozenset(
    {
        "/Type",
        "/Subtype",
        "/Width",
        "/Height",
        "/BitsPerComponent",
        "/ColorSpace",
        "/Length",
        "/Filter",
        "/Interpolate",
        "/Name",
    }
)
_MAX_IMAGE_PIXELS = 20_000_000
_TOTAL_PIXEL_BUDGET = 160_000_000


def _placements(page: pikepdf.Page, dpi: int) -> dict[str, tuple[int, int]]:
    # The largest occurrence wins. The lengths of the axes include skew and rotation.
    unit = float(page.obj.get("/UserUnit", 1))
    if not math.isfinite(unit) or not 0 < unit <= 75000:
        return {}
    limits: dict[str, tuple[int, int]] = {}
    for key, matrix in get_objects_with_ctm(page):
        a, b, c, d, _, _ = matrix.shorthand
        width, height = math.hypot(a, b) * unit, math.hypot(c, d) * unit
        if not (0 < width <= 14400 and 0 < height <= 14400):
            return {}
        old_width, old_height = limits.get(key, (0, 0))
        limits[key] = (
            max(old_width, math.ceil(width * dpi / 72)),
            max(old_height, math.ceil(height * dpi / 72)),
        )
    return limits


def _eligible(image: pikepdf.Stream, large_only: bool) -> bool:
    return (
        set(image.keys()) <= _SIMPLE_IMAGE_KEYS
        and image.get("/Filter") in (None, pikepdf.Name.DCTDecode, pikepdf.Name.FlateDecode)
        and image.get("/ColorSpace") in (pikepdf.Name.DeviceRGB, pikepdf.Name.DeviceGray)
        and image.get("/BitsPerComponent") == 8
        and type(image.get("/Width")) is int
        and type(image.get("/Height")) is int
        and min(image.Width, image.Height) > 0
        and (1_000_000 if large_only else 1) <= image.Width * image.Height <= _MAX_IMAGE_PIXELS
        and 0 < image.get("/Length", 0) <= 64 * 1024**2
    )


def _smaller_image(
    pdf: pikepdf.Pdf, image: pikepdf.Stream, size: tuple[int, int], quality: int
) -> pikepdf.Object | None:
    mode = "RGB" if image.ColorSpace == pikepdf.Name.DeviceRGB else "L"
    with pikepdf.PdfImage(image).as_pil_image() as pixels:
        if pixels.size != (image.Width, image.Height) or pixels.mode != mode:
            return None
        encoded = io.BytesIO()
        with pixels.resize(size, Image.Resampling.LANCZOS) as resized:
            resized.save(encoded, format="JPEG", quality=quality)
    if encoded.tell() >= image.Length:
        return None
    encoded.seek(0)
    with Image.open(encoded, formats=("JPEG",)) as check:
        check.load()
        if check.size != size or check.mode != mode:
            return None
    result = pdf.make_stream(encoded.getvalue())
    result.Type = pikepdf.Name.XObject
    result.Subtype = pikepdf.Name.Image
    result.Width, result.Height = size
    result.ColorSpace = image.ColorSpace
    result.BitsPerComponent = 8
    result.Filter = pikepdf.Name.DCTDecode
    if "/Interpolate" in image:
        result.Interpolate = image.Interpolate
    return result


def reduce_images(pdf: pikepdf.Pdf, options: CompressionOptions) -> None:
    """Replace local references only. Other uses of shared images remain untouched."""
    if options.dpi is None:
        return
    budget = _TOTAL_PIXEL_BUDGET
    cache: dict[tuple[tuple[int, int], int, int], pikepdf.Object | None] = {}
    for page in pdf.pages:
        images = page.get_images()
        if not images:
            continue
        replacements = {}
        for key, (width, height) in _placements(page, options.dpi).items():
            image = images.get(key)
            if not isinstance(image, pikepdf.Stream):
                continue
            if "/Length" not in image:
                image.read_raw_bytes()  # qpdf then writes the length of what it recompressed
            if not _eligible(image, options.large_images_only):
                continue
            ratio = max(width / image.Width, height / image.Height)
            if ratio >= 1:
                continue
            size = math.ceil(image.Width * ratio), math.ceil(image.Height * ratio)
            identity = image.objgen, *size
            if identity not in cache:
                budget -= int(image.Width) * int(image.Height)
                if budget < 0:
                    raise PdfStructureTooComplexError()
                cache[identity] = _smaller_image(pdf, image, size, options.jpeg_quality)
            if cache[identity] is not None:
                replacements[key] = cache[identity]
        if replacements:
            resources = copy.copy(page_resources(page))
            objects = copy.copy(resources.XObject)
            for key, new in replacements.items():
                objects[key] = new
            resources.XObject = objects
            page.Resources = resources
