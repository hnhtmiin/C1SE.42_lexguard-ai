"""Test trich_xuat (API Contract 3.1) — thuần, không cần DB/mạng."""
from io import BytesIO

import pymupdf
import pytest
from docx import Document

from app.services.extraction_service import UnsupportedFileType, duoi_tep, trich_xuat


def _docx_bytes(*doan: str) -> bytes:
    tai_lieu = Document()
    for d in doan:
        tai_lieu.add_paragraph(d)
    buf = BytesIO()
    tai_lieu.save(buf)
    return buf.getvalue()


def _pdf_bytes(*dong: str) -> bytes:
    tai_lieu = pymupdf.open()
    trang = tai_lieu.new_page()
    for i, dong in enumerate(dong):
        trang.insert_text((72, 72 + i * 20), dong)
    data = tai_lieu.tobytes()
    tai_lieu.close()
    return data


def test_duoi_tep_chuan_hoa():
    assert duoi_tep("hop_dong.DOCX") == ".docx"
    assert duoi_tep("C:/tmp/anh.jpg") == ".jpg"
    assert duoi_tep("khong_duoi") == ""


def test_docx_lay_du_tung_doan():
    data = _docx_bytes("HOP DONG LAO DONG", "Dieu 3. Thoi gian thu viec la 90 ngay.")
    text, phuong_thuc, do_tin_cay = trich_xuat(data, "hop_dong.docx")

    assert phuong_thuc == "docx"
    assert do_tin_cay is None  # chỉ OCR mới có độ tin cậy
    assert "Dieu 3. Thoi gian thu viec la 90 ngay." in text


def test_pdf_doc_duoc_chu():
    text, phuong_thuc, do_tin_cay = trich_xuat(_pdf_bytes("Dieu 1. Cong viec"), "hop_dong.pdf")

    assert phuong_thuc == "pdf"
    assert do_tin_cay is None
    assert "Dieu 1. Cong viec" in text


@pytest.mark.parametrize("ten", ["hop_dong.txt", "hop_dong", "hop_dong.doc"])
def test_duoi_khong_hop_le_thi_bao_loi(ten):
    with pytest.raises(UnsupportedFileType):
        trich_xuat(b"noi dung", ten)


def test_anh_chua_ho_tro_ocr():
    with pytest.raises(UnsupportedFileType):
        trich_xuat(b"\xff\xd8\xff", "chup_anh.jpg")
