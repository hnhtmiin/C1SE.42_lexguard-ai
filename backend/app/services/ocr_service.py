"""Local Tesseract OCR with a stable baseline and opt-in experiments."""

import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field, replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from app.core.ocr_runtime import tessdata_dir, tesseract_command
from app.services.ocr_fields import finalize
from app.services.ocr_preprocessing import PREPROCESS_FLAGS, DebugImage, orientation_candidates, prepare_image

BUNDLED_TESSDATA = Path(__file__).with_name("tessdata")
EMBEDDED_OCR = Path(__file__).with_name("embedded_ocr.py")
WORKER_ROOT = Path(__file__).resolve().parents[2]
ENGINE_FLAGS = {"tsv", "best", "line-retry", "digit-retry", "page-retry", "preserve-spaces", "user-words", "user-patterns"}
OCR_FLAGS = PREPROCESS_FLAGS | ENGINE_FLAGS | {"cuda", "nfc", "spacing", "numeric-cleanup", "validate", "headers", "pdf-raster"}


class OCRUnavailable(Exception):
    """Missing local OCR executable, language files or decoder."""


@dataclass(frozen=True)
class OCRConfig:
    flags: frozenset[str] = field(default_factory=frozenset)
    psm: int = 3
    language: str = "vie+eng"
    command: str = "tesseract"
    tessdata: str | None = None
    best_data: str | None = None
    words: str | None = None
    patterns: str | None = None
    gpu_batch_size: int = 8
    gpu_canvas_size: int = 2560

    def __post_init__(self):
        if unknown := self.flags - OCR_FLAGS:
            raise ValueError(f"Cờ OCR không hợp lệ: {', '.join(sorted(unknown))}")
        if self.psm not in (3, 4, 6):
            raise ValueError("OCR_PSM phải là 3, 4 hoặc 6.")
        if not all(language.replace("_", "").isalnum() for language in self.language.split("+")):
            raise ValueError("OCR_LANGUAGE phải là tên dữ liệu Tesseract, ví dụ vie hoặc vie+eng.")


@dataclass
class OCRResult:
    text: str
    quality: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


def configured_ocr() -> OCRConfig:
    from app.core.config import settings

    flags = {flag for flag in map(str.strip, settings.OCR_FEATURES.split(",")) if flag}
    # New scan sends a single image-only PDF when the user selects multiple photos.
    flags.add("pdf-raster")
    best_data = settings.OCR_TESSDATA_BEST
    if "auto" in flags:
        flags.remove("auto")
        flags.update({"paper-focus", "deskew", "quality", "nfc", "validate"})
        if shutil.which(tesseract_command(settings.TESSERACT_CMD)):
            flags.update({"tsv", "page-retry", "line-retry", "digit-retry"})
            best_data = best_data or str(WORKER_ROOT / ".ocr" / "tessdata_best")
            if _models(best_data, settings.OCR_LANGUAGE):
                flags.add("best")
            else:
                flags.add("scale")
    try:
        return OCRConfig(
            flags=frozenset(flags),
            gpu_batch_size=settings.OCR_GPU_BATCH_SIZE, gpu_canvas_size=settings.OCR_GPU_CANVAS_SIZE,
            psm=settings.OCR_PSM, language=settings.OCR_LANGUAGE, command=settings.TESSERACT_CMD,
            tessdata=tessdata_dir(settings.TESSDATA_PREFIX), best_data=best_data,
            words=settings.OCR_USER_WORDS, patterns=settings.OCR_USER_PATTERNS,
        )
    except ValueError as exc:
        raise OCRUnavailable("Kiểm tra cấu hình OCR_FEATURES, OCR_LANGUAGE và OCR_PSM.") from exc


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


def _models(directory: str | None, language: str) -> bool:
    return bool(directory) and all(
        (Path(directory) / f"{lang}.traineddata").is_file() for lang in language.split("+")
    )


def _run(command, prepared, timeout, *, scratch=None):
    try:
        kwargs = {}
        if scratch:
            kwargs = {"cwd": WORKER_ROOT, "env": {
                **os.environ, "TEMP": scratch, "TMP": scratch, "TMPDIR": scratch,
            }}
        return subprocess.run(command, input=prepared, capture_output=True, timeout=timeout,
                              check=True, **kwargs).stdout.decode("utf-8")
    except FileNotFoundError as exc:
        raise OCRUnavailable("Không tìm thấy Tesseract. Kiểm tra TESSERACT_CMD.") from exc
    except subprocess.CalledProcessError as exc:
        diagnostics = exc.stderr or b""
        if any(marker in diagnostics for marker in
               (b"Error opening data file", b"Failed loading language", b"tessdata")):
            raise OCRUnavailable("Kiểm tra dữ liệu ngôn ngữ trong TESSDATA_PREFIX và OCR_TESSDATA_BEST.") from exc
        if b"TesseractNotFoundError" in diagnostics:
            raise OCRUnavailable("Không tìm thấy Tesseract. Kiểm tra TESSERACT_CMD.") from exc
        raise OCRUnavailable("Tesseract không xử lý được ảnh trong cấu hình hiện tại.") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise OCRUnavailable("OCR không hoàn tất. Vui lòng thử ảnh rõ hơn hoặc tắt các cờ thử nghiệm.") from exc


def _legacy(prepared, config: OCRConfig) -> str:
    for directory in (config.tessdata, str(BUNDLED_TESSDATA)):
        if _models(directory, config.language):
            command = [sys.executable, "-B", str(EMBEDDED_OCR), config.language, directory]
            return _run(command, prepared, 45).strip()
    command = [tesseract_command(config.command), "stdin", "stdout", "-l", config.language, "--dpi", "300"]
    if config.tessdata:
        command.extend(["--tessdata-dir", config.tessdata])
    return _run(command, prepared, 45).strip()


def _checked_file(path: str | None, flag: str, setting: str) -> str:
    if not path or not Path(path).is_file():
        raise OCRUnavailable(f"Cờ {flag} cần tệp cục bộ trong {setting}.")
    return str(Path(path).resolve())


def _advanced(prepared, config: OCRConfig) -> tuple[str, set[int], list[str]]:
    flags = config.flags
    executable = tesseract_command(config.command)
    if Path(executable).is_file():
        executable = str(Path(executable).resolve())
    directory = config.tessdata
    if "best" in flags:
        directory = config.best_data
        if not _models(directory, config.language):
            raise OCRUnavailable("OCR_TESSDATA_BEST thiếu traineddata cho ngôn ngữ đã chọn.")
    elif not directory and _models(str(BUNDLED_TESSDATA), config.language):
        directory = str(BUNDLED_TESSDATA)
    options = {
        "flags": sorted(flags), "psm": config.psm, "language": config.language, "command": executable,
        "tessdata": str(Path(directory).resolve()) if directory else None,
        "words": _checked_file(config.words, "user-words", "OCR_USER_WORDS") if "user-words" in flags else None,
        "patterns": _checked_file(config.patterns, "user-patterns", "OCR_USER_PATTERNS") if "user-patterns" in flags else None,
    }
    with TemporaryDirectory(prefix="lexguard-upload-") as scratch:
        stdout = _run([sys.executable, "-B", "-m", "app.services.ocr_tesseract", json.dumps(options)],
                      prepared, 90, scratch=scratch)
    result = json.loads(stdout)
    return result["text"], set(result["reread"]), result.get("warnings", [])


_VIETNAMESE_WORDS = set(
    "của và các được theo tại ngày tháng năm trong với cho có này bên điều hợp đồng người "
    "lao động công việc thời hạn địa chỉ tiền số tài khoản".split()
)


def _orientation_score(text: str) -> int:
    words = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text.casefold()))
    common = sum(word in _VIETNAMESE_WORDS for word in words)
    return common * 8 + sum(len(word) >= 3 for word in words) - sum(len(word) == 1 for word in words)


def _read_prepared(image: Image.Image, config: OCRConfig, debug: DebugImage | None) -> OCRResult:
    flags = set(config.flags)
    try:
        prepared, quality = prepare_image(image, flags, debug)
    except ImportError as exc:
        raise OCRUnavailable("Thiếu OpenCV để chạy cờ tiền xử lý OCR.") from exc
    if quality and any(s.startswith("Ảnh quá nhỏ") for s in quality):
        return OCRResult("", quality)
    if "cuda" in flags and config.language in {"vie", "vie+eng"}:
        from app.services.ocr_gpu import recognize_gpu

        gpu = recognize_gpu(prepared, batch_size=config.gpu_batch_size, canvas_size=config.gpu_canvas_size)
        if gpu is not None:
            raw, warnings = gpu
            text, issues = finalize(raw, flags)
            return OCRResult(text, quality, issues + warnings)
    with BytesIO() as png:
        prepared.save(png, format="PNG")
        data = png.getvalue()
    reread = set()
    warnings = []
    if flags & ENGINE_FLAGS or config.psm != 3:
        text, reread, warnings = _advanced(data, config)
    else:
        text = _legacy(data, config)
    text, issues = finalize(text, flags, reread)
    return OCRResult(text, quality, issues + warnings)


def read_page(image: Image.Image, config: OCRConfig, debug: DebugImage | None = None) -> OCRResult:
    try:
        candidates = orientation_candidates(image, set(config.flags))
    except ImportError as exc:
        raise OCRUnavailable("Thiếu OpenCV để xác định chiều chữ trong ảnh.") from exc
    if len(candidates) == 1:
        return _read_prepared(candidates[0], config, debug)

    # Read both directions because geometric line detection cannot tell which
    # end is up. Each crop contains the same paper and uses the same settings.
    if not config.flags & (PREPROCESS_FLAGS - {"no-exif", "no-auto-orient"}):
        config = replace(config, flags=config.flags | {"scale", "clahe"})
    results = []
    for degrees, candidate in zip((90, 270), candidates):
        def save(stage, photo):
            debug(f"rotate-{degrees}-{stage}", photo)

        results.append(_read_prepared(candidate, config, save if debug else None))
    return max(results, key=lambda result: _orientation_score(result.text))


def read_image_result(
    data: bytes, extension: str, config: OCRConfig, debug: DebugImage | None = None,
) -> OCRResult:
    with _decode_image(data, extension) as image:
        return read_page(image, config, debug)


def read_image_text(data: bytes, extension: str) -> str:
    return read_image_result(data, extension, configured_ocr()).text
