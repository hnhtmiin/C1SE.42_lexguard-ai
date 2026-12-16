"""Trích xuất văn bản từ tệp người dùng tải lên (API Contract 3.1).

Tệp chỉ nằm trong bộ nhớ đúng một request rồi biến mất — không ghi ra đĩa (NFR03).
Chỉ hỗ trợ đúng những định dạng hợp đồng cho phép: pdf, docx, ảnh (OCR).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO

import pymupdf
from docx import Document
from PIL import Image

from app.services.ocr_overlap import trim_overlap
from app.services.ocr_service import OCRConfig, configured_ocr, read_image_result, read_page

# Khớp giới hạn FilePicker bên app: quá cỡ thì trả 413 FILE_TOO_LARGE
GIOI_HAN_BYTE = 10 * 1024 * 1024

_PDF = {".pdf"}
_DOCX = {".docx"}
_ANH = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".dng"}
_PHOTO_BATCH = "contract-scan.pdf"  # Filename sent by the New scan photo flow.


class UnsupportedFileType(Exception):
    """Định dạng tệp không nằm trong danh sách hợp đồng cho phép → 415."""


class OCRPageLimit(ValueError):
    """The PDF has more scanned pages than this upload can process."""


@dataclass
class Extraction:
    text: str
    method: str
    quality: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


def duoi_tep(filename: str) -> str:
    """'.PDF' → '.pdf'; tên tệp không có phần mở rộng → ''."""
    ten = filename.replace("\\", "/").rsplit("/", 1)[-1]
    if "." not in ten:
        return ""
    return "." + ten.rsplit(".", 1)[1].lower()


def _docx(data: bytes) -> str:
    tai_lieu = Document(BytesIO(data))
    doan = [p.text for p in tai_lieu.paragraphs]
    # Nội dung nằm trong bảng (nhiều hợp đồng mẫu) không phải paragraph
    for bang in tai_lieu.tables:
        for hang in bang.rows:
            for o in hang.cells:
                doan.append(o.text)
    return "\n".join(doan)


def _pdf(
    data: bytes, config: OCRConfig, *, merge_photos: bool = False, photo_scan: bool = False,
) -> Extraction:
    parts = []
    quality = []
    issues = []
    scanned = 0
    previous_photo = ""
    with pymupdf.open(stream=data, filetype="pdf") as tai_lieu:
        if photo_scan and not 1 <= len(tai_lieu) <= 12:
            raise OCRPageLimit("Mỗi lượt quét hỗ trợ từ 1 đến 12 ảnh.")
        for trang in tai_lieu:
            text = trang.get_text()
            if photo_scan and (text.strip() or not trang.get_image_info()):
                raise UnsupportedFileType("PDF từ luồng quét phải gồm các trang ảnh. Hãy dùng Choose file cho PDF thông thường.")
            if photo_scan or (not text.strip() and "pdf-raster" in config.flags):
                scanned += 1
                if scanned > 12:
                    raise OCRPageLimit("Tệp có hơn 12 trang cần OCR. Hãy chia tệp PDF thành các phần nhỏ hơn.")
                scale = min(300 / 72, 3600 / max(trang.rect.width, trang.rect.height))
                pixmap = trang.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csGRAY)
                result = read_page(
                    Image.frombytes("L", (pixmap.width, pixmap.height), pixmap.samples), config
                )
                page = f"Trang {trang.number + 1}"
                text = result.text
                quality.extend(f"{page} · {message}" for message in result.quality)
                issues.extend(f"{page} · {message}" for message in result.issues)
                if not text.strip():
                    quality.append(f"{page} · Không đọc được chữ.")
                next_photo = text
                if merge_photos and previous_photo:
                    text, conflict = trim_overlap(previous_photo, text)
                    if conflict:
                        issues.append(f"Ảnh {trang.number}–{trang.number + 1} có số khác nhau trong phần chụp trùng.")
                previous_photo = next_photo
            else:
                previous_photo = ""
            parts.append(text)
    return Extraction("\n".join(parts), "ocr" if scanned else "pdf", quality, issues)


def extract_contract(
    data: bytes, filename: str, config: OCRConfig | None = None, *, photo_scan: bool = False,
) -> Extraction:
    duoi = duoi_tep(filename)

    if duoi in _PDF:
        name = filename.replace("\\", "/").rsplit("/", 1)[-1].casefold()
        return _pdf(
            data, config or configured_ocr(),
            merge_photos=photo_scan or name == _PHOTO_BATCH,
            photo_scan=photo_scan,
        )

    if duoi in _DOCX and not photo_scan:
        return Extraction(_docx(data), "docx")

    if duoi in _ANH:
        result = read_image_result(data, duoi, config or configured_ocr())
        return Extraction(result.text, "ocr", result.quality, result.issues)

    raise UnsupportedFileType(
        f"Định dạng '{duoi or filename}' không được hỗ trợ. Chỉ nhận PDF, DOCX, JPG, JPEG, PNG, HEIC, HEIF và DNG."
    )


def trich_xuat(data: bytes, filename: str) -> tuple[str, str, float | None]:
    """Compatibility entry point for callers using the original API tuple."""
    result = extract_contract(data, filename)
    return result.text, result.method, None
