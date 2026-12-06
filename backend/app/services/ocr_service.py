"""Chuẩn hóa ảnh và chạy OCR Tesseract trong tiến trình riêng."""

import subprocess
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from app.core.config import settings
from app.core.ocr_runtime import tessdata_dir, tesseract_command


BUNDLED_TESSDATA = Path(__file__).with_name("tessdata")
EMBEDDED_OCR = Path(__file__).with_name("embedded_ocr.py")


class OCRUnavailable(Exception):
    """Máy chủ thiếu bộ giải mã, Tesseract hoặc dữ liệu ngôn ngữ."""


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

    configured_dir = tessdata_dir(settings.TESSDATA_PREFIX)
    languages = settings.OCR_LANGUAGE.split("+")
    embedded_data = next(
        (
            directory for directory in (configured_dir, str(BUNDLED_TESSDATA))
            if directory and all((Path(directory) / f"{lang}.traineddata").is_file() for lang in languages)
        ),
        None,
    )
    if embedded_data:
        command = [sys.executable, "-B", str(EMBEDDED_OCR), settings.OCR_LANGUAGE, embedded_data]
    else:
        # Preserve support for languages provided by a system Tesseract installation.
        command = [tesseract_command(settings.TESSERACT_CMD), "stdin", "stdout", "-l", settings.OCR_LANGUAGE, "--dpi", "300"]
        if configured_dir:
            command.extend(["--tessdata-dir", configured_dir])

    try:
        result = subprocess.run(
            command,
            input=prepared,
            capture_output=True,
            timeout=45,
            check=True,
        )
    except FileNotFoundError as exc:
        if embedded_data:
            raise OCRUnavailable("Máy chủ không khởi động được tiến trình OCR Python.") from exc
        raise OCRUnavailable("Máy chủ chưa tìm thấy Tesseract. Kiểm tra TESSERACT_CMD.") from exc
    except subprocess.CalledProcessError as exc:
        diagnostics = exc.stderr or b""
        if b"Error opening data file" in diagnostics or b"Failed loading language" in diagnostics:
            raise OCRUnavailable("Máy chủ thiếu dữ liệu ngôn ngữ OCR. Kiểm tra TESSDATA_PREFIX và OCR_LANGUAGE.") from exc
        if embedded_data:
            raise OCRUnavailable("Không chạy được OCR tích hợp. Kiểm tra gói PyMuPDF trên máy chủ.") from exc
        raise OCRUnavailable("Tesseract không xử lý được ảnh. Vui lòng thử lại.") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise OCRUnavailable("Dịch vụ đọc ảnh trên máy chủ chưa sẵn sàng. Vui lòng thử lại sau.") from exc

    return result.stdout.decode("utf-8").strip()
