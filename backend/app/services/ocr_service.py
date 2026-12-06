"""Chuẩn hóa ảnh và chạy Tesseract qua stdin/stdout."""

import os
import shutil
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from app.core.config import settings


class OCRUnavailable(Exception):
    """Máy chủ thiếu bộ giải mã, Tesseract hoặc dữ liệu ngôn ngữ."""


def _tesseract_command() -> str:
    configured = settings.TESSERACT_CMD
    if configured != "tesseract" or os.name != "nt":
        return configured
    in_path = shutil.which(configured)
    if in_path:
        return in_path
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(key)
        if root:
            candidate = Path(root) / "Tesseract-OCR" / "tesseract.exe"
            if candidate.is_file():
                return str(candidate)
    return configured


def _decode_image(data: bytes, extension: str) -> Image.Image:
    stream = BytesIO(data)
    if extension in {".heic", ".heif"}:
        try:
            from pillow_heif import open_heif
        except ImportError as exc:
            raise OCRUnavailable("Backend thiếu thư viện đọc ảnh HEIC/HEIF.") from exc
        return open_heif(stream).to_pillow()

    if extension == ".dng":
        try:
            import rawpy
        except ImportError as exc:
            raise OCRUnavailable("Backend thiếu thư viện đọc ảnh DNG.") from exc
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

    command = [_tesseract_command(), "stdin", "stdout", "-l", settings.OCR_LANGUAGE, "--dpi", "300"]
    if settings.TESSDATA_PREFIX:
        command.extend(["--tessdata-dir", settings.TESSDATA_PREFIX])

    try:
        result = subprocess.run(
            command,
            input=prepared,
            capture_output=True,
            timeout=45,
            check=True,
        )
    except FileNotFoundError as exc:
        raise OCRUnavailable("Máy chủ chưa tìm thấy Tesseract. Kiểm tra TESSERACT_CMD.") from exc
    except subprocess.CalledProcessError as exc:
        diagnostics = exc.stderr or b""
        if b"Error opening data file" in diagnostics or b"Failed loading language" in diagnostics:
            raise OCRUnavailable("Máy chủ thiếu dữ liệu ngôn ngữ OCR. Kiểm tra TESSDATA_PREFIX và OCR_LANGUAGE.") from exc
        raise OCRUnavailable("Tesseract không xử lý được ảnh. Vui lòng thử lại.") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise OCRUnavailable("Dịch vụ đọc ảnh trên máy chủ chưa sẵn sàng. Vui lòng thử lại sau.") from exc

    return result.stdout.decode("utf-8").strip()
