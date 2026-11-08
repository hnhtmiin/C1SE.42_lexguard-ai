"""Trích xuất văn bản từ tệp người dùng tải lên (API Contract 3.1).

Tệp chỉ nằm trong bộ nhớ đúng một request rồi biến mất — không ghi ra đĩa (NFR03).
Chỉ hỗ trợ đúng những định dạng hợp đồng cho phép: pdf, docx, ảnh (OCR).
"""
from __future__ import annotations

from io import BytesIO

import pymupdf
from docx import Document

# Khớp giới hạn FilePicker bên app: quá cỡ thì trả 413 FILE_TOO_LARGE
GIOI_HAN_BYTE = 10 * 1024 * 1024

_PDF = {".pdf"}
_DOCX = {".docx"}
_ANH = {".jpg", ".jpeg", ".png"}


class UnsupportedFileType(Exception):
    """Định dạng tệp không nằm trong danh sách hợp đồng cho phép → 415."""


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


def _pdf(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as tai_lieu:
        return "\n".join(trang.get_text() for trang in tai_lieu)


def trich_xuat(data: bytes, filename: str) -> tuple[str, str, float | None]:
    """→ (text, extraction_method, ocr_confidence).

    extraction_method ∈ {"pdf", "docx", "ocr"} theo API Contract 3.1.
    Ném UnsupportedFileType nếu đuôi tệp không được hỗ trợ.
    """
    duoi = duoi_tep(filename)

    if duoi in _PDF:
        return _pdf(data), "pdf", None

    if duoi in _DOCX:
        return _docx(data), "docx", None

    if duoi in _ANH:
        # shortcut: OCR ảnh chưa làm (bước 4), tạm trả 415; thêm ở extract_ocr khi cần chụp ảnh hợp đồng
        raise UnsupportedFileType(
            "Chưa hỗ trợ đọc ảnh (OCR). Vui lòng tải lên tệp PDF hoặc DOCX."
        )

    raise UnsupportedFileType(
        f"Định dạng '{duoi or filename}' không được hỗ trợ. Chỉ nhận .pdf, .docx, .jpg, .jpeg, .png."
    )
