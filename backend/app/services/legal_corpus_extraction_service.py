
"""Extraction and validation for Admin Legal Corpus uploads.

This module does not write to PostgreSQL, FAISS, or Neo4j.
"""

from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
import re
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
    appendices: list[dict] = field(default_factory=list)


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# Matches standalone appendix headings, for example:
# Phụ lục
# Phụ lục I
# Phụ lục 1
# Phụ lục số 01
APPENDIX_HEADING_PATTERN = re.compile(
    r"^\s*PHỤ\s+LỤC"
    r"(?:\s+(?:SỐ\s+)?([IVXLCDM]+|\d+[A-Z]?))?"
    r"\s*$",
    re.IGNORECASE,
)


def _split_appendices(text: str) -> tuple[str, list[dict]]:
    """Split appendix sections from the main legal document.

    The article text is returned separately so that appendices are never
    passed to the shared legal article chunker.
    """

    lines = text.splitlines()
    appendix_positions = []

    for index, line in enumerate(lines):
        match = APPENDIX_HEADING_PATTERN.match(line)

        if match:
            appendix_positions.append(
                {
                    "line_index": index,
                    "number": match.group(1),
                }
            )

    if not appendix_positions:
        return text, []

    first_appendix_index = appendix_positions[0]["line_index"]

    article_text = "\n".join(lines[:first_appendix_index]).strip()
    appendices = []

    for position_index, position in enumerate(appendix_positions):
        start = position["line_index"]

        if position_index + 1 < len(appendix_positions):
            end = appendix_positions[position_index + 1]["line_index"]
        else:
            end = len(lines)

        appendix_lines = lines[start:end]
        appendix_content = "\n".join(appendix_lines).strip()

        if not appendix_content:
            continue

        appendix_number = position["number"] or str(
            len(appendices) + 1
        )

        title = None

        for line in appendix_lines[1:]:
            candidate = line.strip()

            if candidate:
                title = candidate
                break

        appendices.append(
            {
                "appendix_number": appendix_number,
                "title": title,
                "content": appendix_content,
            }
        )

    return article_text, appendices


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

    # Separate appendices before calling the shared article chunker.
    article_text, appendices = _split_appendices(text)

    if not article_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Không tìm thấy nội dung Điều luật trước phần Phụ lục.",
        )

    chunks = chunk_law_text(article_text)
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

    if appendices:
        warnings = list(warnings)
        warnings.append(
            f"Đã nhận diện {len(appendices)} Phụ lục. "
            "Nội dung Phụ lục được tách riêng và chưa đưa vào Article chunks."
        )

    return LegalCorpusExtractionResult(
        filename=filename,
        file_type=extension.lstrip("."),
        text=text,
        chunks=chunks,
        warnings=warnings,
        appendices=appendices,
    )
