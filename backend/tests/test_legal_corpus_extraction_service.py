
from io import BytesIO

import pymupdf
import pytest
from docx import Document
from fastapi import HTTPException

from app.services.legal_corpus_extraction_service import (
    extract_legal_corpus_file,
)


def tao_docx(co_bang=False):
    document = Document()
    document.add_paragraph("Văn bản pháp luật")

    if co_bang:
        table = document.add_table(rows=2, cols=1)
        table.cell(0, 0).text = "Điều 1. Phạm vi điều chỉnh"
        table.cell(1, 0).text = "Nội dung quy định tại điều này."
    else:
        document.add_paragraph("Điều 1. Phạm vi điều chỉnh")
        document.add_paragraph("Nội dung quy định tại điều này.")

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def tao_pdf(cac_trang):
    document = pymupdf.open()
    font = "C:/Windows/Fonts/arial.ttf"

    for noi_dung in cac_trang:
        page = document.new_page()

        if noi_dung:
            page.insert_text(
                (72, 72),
                noi_dung,
                fontfile=font,
                fontname="arial",
            )

    data = document.tobytes()
    document.close()
    return data


def test_txt_hop_le():
    result = extract_legal_corpus_file(
        "test.txt",
        "Điều 1. Phạm vi điều chỉnh\nNội dung quy định.".encode("utf-8"),
    )

    assert result.file_type == "txt"
    assert len(result.chunks) == 1
    assert result.chunks[0]["article_number"] == "Điều 1"


def test_txt_sai_utf8():
    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("test.txt", b"\xff\xfe\xfa")

    assert exc.value.status_code == 422


def test_docx_thong_thuong():
    result = extract_legal_corpus_file(
        "test.docx",
        tao_docx(),
    )

    assert result.file_type == "docx"
    assert len(result.chunks) == 1


def test_docx_co_bang():
    result = extract_legal_corpus_file(
        "test.docx",
        tao_docx(co_bang=True),
    )

    assert result.file_type == "docx"
    assert len(result.chunks) == 1
    assert "Nội dung quy định tại điều này." in result.text


def test_docx_gia_mao():
    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("fake.docx", b"not a zip")

    assert exc.value.status_code == 415


def test_pdf_co_van_ban():
    data = tao_pdf([
        "Điều 1. Phạm vi điều chỉnh\nNội dung quy định tại điều 1.",
        "Điều 2. Đối tượng áp dụng\nNội dung quy định tại điều 2.",
    ])

    result = extract_legal_corpus_file("test.pdf", data)

    assert result.file_type == "pdf"
    assert len(result.chunks) == 2
    assert result.chunks[0]["article_number"] == "Điều 1"
    assert result.chunks[1]["article_number"] == "Điều 2"


def test_pdf_scan_toan_bo():
    data = tao_pdf([""])

    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("scan.pdf", data)

    assert exc.value.status_code == 422


def test_pdf_scan_hon_hop():
    data = tao_pdf([
        "Điều 1. Phạm vi điều chỉnh",
        "",
    ])

    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("mixed.pdf", data)

    assert exc.value.status_code == 422
    assert "[2]" in exc.value.detail


def test_pdf_sai_chu_ky():
    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("fake.pdf", b"not a pdf")

    assert exc.value.status_code == 415


def test_file_rong():
    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("empty.txt", b"")

    assert exc.value.status_code == 400


def test_file_vuot_gioi_han(monkeypatch):
    from app.services import legal_corpus_extraction_service as service

    monkeypatch.setattr(service.settings, "MAX_UPLOAD_MB", 1)

    with pytest.raises(HTTPException) as exc:
        extract_legal_corpus_file("large.txt", b"a" * (1024 * 1024 + 1))

    assert exc.value.status_code == 413
