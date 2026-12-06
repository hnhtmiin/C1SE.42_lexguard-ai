"""Chuẩn hóa ảnh và chạy Tesseract qua stdin/stdout."""

import subprocess
from io import BytesIO

from PIL import Image, ImageOps

from app.core.config import settings


class OCRUnavailable(Exception):
    """Máy chủ thiếu bộ giải mã, Tesseract hoặc dữ liệu ngôn ngữ."""


def _decode_image(data: bytes, extension: str) -> Image.Image:
    stream = BytesIO(data)
    if extension in {".heic", ".heif"}:
        try:
            from pillow_heif import open_heif
        except ImportError as exc:
            raise OCRUnavailable from exc
        return open_heif(stream).to_pillow()

    if extension == ".dng":
        try:
            import rawpy
        except ImportError as exc:
            raise OCRUnavailable from exc
        with rawpy.imread(stream) as raw:
            return Image.fromarray(raw.postprocess(half_size=True, use_camera_wb=True))

    return Image.open(stream, formats=["JPEG", "PNG"])


def read_image_text(data: bytes, extension: str) -> str:
    with _decode_image(data, extension) as source:
        image = ImageOps.exif_transpose(source)
        image.thumbnail((4096, 4096))
        if "A" in image.getbands() or "transparency" in image.info:
            foreground = image.convert("RGBA")
            image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), foreground)
        image = ImageOps.grayscale(image)
        with BytesIO() as png:
            image.save(png, format="PNG")
            prepared = png.getvalue()

    try:
        result = subprocess.run(
            [settings.TESSERACT_CMD, "stdin", "stdout", "-l", settings.OCR_LANGUAGE, "--dpi", "300"],
            input=prepared,
            capture_output=True,
            timeout=45,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise OCRUnavailable from exc

    return result.stdout.decode("utf-8").strip()
