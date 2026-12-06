
"""Extraction and validation for Admin Legal Corpus uploads.

This module does not write to PostgreSQL, FAISS, or Neo4j.
"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import zipfile

import pymupdf
from docx import Document
from fastapi import HTTPException

from app.core.config import settings
from app.rag.chunker import chunk_law_text
from app.rag.law_json import kiem_tra_chunks


@dataclass
class LegalCorpusExtractionResult:
    filename: str
    file_type: str
    text: str
    chunks: list[dict]
    warnings: list[str]


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_file_signature(extension: str, data: bytes) -> None:
    """Validate actual file format instead of trusting its extension."""

    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=415,
                detail="Nội dung file không đúng định dạng PDF.",
            )

    elif extension == ".docx":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                names = set(archive.namelist())

                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml",
                }

                if not required_files.issubset(names):
                    raise HTTPException(
                        status_code=415,
                        detail="File không có cấu trúc DOCX hợp lệ.",
                    )

        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=415,
                detail="File DOCX không phải ZIP hợp lệ.",
            )

    elif extension == ".txt":
        if b"\x00" in data:
            raise HTTPException(
                status_code=415,
                detail="File TXT chứa byte NUL, không đúng định dạng văn bản.",
            )


def extract_legal_corpus_file(
    filename: str,
    data: bytes,
) -> LegalCorpusExtractionResult:
    """Validate and extract a legal document without persisting it."""

    if not filename or not filename.strip():
        raise HTTPException(
            status_code=400,
            detail="Tên file không hợp lệ.",
        )

    if not data:
        raise HTTPException(
            status_code=400,
            detail="File tải lên rỗng.",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File vượt quá giới hạn {settings.MAX_UPLOAD_MB} MB.",
        )

    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Chỉ hỗ trợ file PDF, DOCX và TXT.",
        )

    validate_file_signature(extension, data)

    try:
        if extension == ".txt":
            text = data.decode("utf-8-sig")

        elif extension == ".docx":
            document = Document(BytesIO(data))

            text_parts = [
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            ]

            for table in document.tables:
                for row in table.rows:
                    cells = [
                        cell.text.strip()
                        for cell in row.cells
                        if cell.text.strip()
                    ]

                    if cells:
                        text_parts.append(" | ".join(cells))

            text = "\n".join(text_parts)

        else:
            with pymupdf.open(stream=data, filetype="pdf") as pdf:
                if pdf.is_encrypted:
                    raise HTTPException(
                        status_code=422,
                        detail="PDF được bảo vệ bằng mật khẩu, không thể đọc.",
                    )

                page_texts = [
                    page.get_text("text").strip()
                    for page in pdf
                ]

                empty_pages = [
                    index + 1
                    for index, page_text in enumerate(page_texts)
                    if not page_text
                ]

                if empty_pages:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            "PDF có trang không trích xuất được văn bản: "
                            f"{empty_pages}. Có thể chứa trang scan; "
                            "OCR chưa được hỗ trợ trong Legal Corpus."
                        ),
                    )

                text = "\n".join(page_texts)

    except HTTPException:
        raise
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=422,
            detail="File TXT không sử dụng mã hóa UTF-8 hợp lệ.",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Không thể đọc file: {type(exc).__name__}.",
        )

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Không trích xuất được nội dung văn bản.",
        )

    chunks = chunk_law_text(text)
    errors, warnings = kiem_tra_chunks(chunks)

    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Văn bản không vượt qua kiểm tra Legal Corpus.",
                "errors": errors,
                "warnings": warnings,
            },
        )

    return LegalCorpusExtractionResult(
        filename=filename,
        file_type=extension.lstrip("."),
        text=text,
        chunks=chunks,
        warnings=warnings,
    )
