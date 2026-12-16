"""Test trich_xuat (API Contract 3.1) — thuần, không cần DB/mạng."""
from io import BytesIO
from subprocess import CalledProcessError, CompletedProcess

import pymupdf
import pytest
from docx import Document
from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError

from app.services.extraction_service import UnsupportedFileType, duoi_tep, trich_xuat
from app.services.ocr_service import EMBEDDED_OCR, OCRUnavailable


@pytest.fixture
def legacy_ocr(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "OCR_FEATURES", "")
    monkeypatch.setattr(settings, "OCR_PSM", 3)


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


@pytest.mark.parametrize("extension, image_format", [("jpg", "JPEG"), ("png", "PNG")])
def test_ocr_camera_image(monkeypatch, extension, image_format, legacy_ocr):
    def run(command, *, input, **kwargs):
        assert str(EMBEDDED_OCR) in command
        with Image.open(BytesIO(input)) as prepared:
            assert prepared.mode == "L"
            assert prepared.format == "PNG"
        return CompletedProcess(command, 0, "Điều 1. Công việc\n".encode())

    monkeypatch.setattr("app.services.ocr_service.subprocess.run", run)
    photo = BytesIO()
    Image.new("RGB", (32, 32), "white").save(photo, format=image_format)

    assert trich_xuat(photo.getvalue(), f"chup_anh.{extension}") == (
        "Điều 1. Công việc", "ocr", None,
    )


def test_corrupt_camera_image_is_a_decode_error():
    with pytest.raises(UnidentifiedImageError):
        trich_xuat(b"\xff\xd8\xff", "chup_anh.jpg")


def test_ocr_uses_bundled_models_without_a_system_executable(monkeypatch, tmp_path):
    from app.core.config import settings
    from app.services import ocr_service

    def system_ocr_not_available(*args, **kwargs):
        pytest.fail("Bundled OCR must not call the system Tesseract executable")

    monkeypatch.setattr(settings, "TESSDATA_PREFIX", str(tmp_path))
    monkeypatch.setattr(settings, "OCR_LANGUAGE", "vie+eng")
    monkeypatch.setattr(settings, "OCR_FEATURES", "")
    monkeypatch.setattr(ocr_service, "tesseract_command", system_ocr_not_available)
    image = Image.new("RGB", (1300, 400), "white")
    canvas = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=55)
    canvas.text((60, 65), "HOP DONG LAO DONG", fill="black", font=font)
    canvas.text((60, 170), "Dieu 1. Thoi han hop dong la 12 thang.", fill="black", font=font)
    photo = BytesIO()
    image.save(photo, format="JPEG", quality=95)

    text, method, _ = trich_xuat(photo.getvalue(), "photo.jpg")

    assert method == "ocr"
    assert "LAO" in text.upper() and "12" in text


@pytest.mark.parametrize(
    "failure, message",
    [
        (FileNotFoundError(), "TESSERACT_CMD"),
        (CalledProcessError(1, "tesseract", stderr=b"Error opening data file"), "TESSDATA_PREFIX"),
    ],
)
def test_ocr_explains_missing_executable_or_language(monkeypatch, tmp_path, failure, message, legacy_ocr):
    def run(*args, **kwargs):
        raise failure

    monkeypatch.setattr("app.services.ocr_service.subprocess.run", run)
    monkeypatch.setattr("app.services.ocr_service.BUNDLED_TESSDATA", tmp_path)
    monkeypatch.setattr("app.services.ocr_service.tessdata_dir", lambda configured: None)
    photo = BytesIO()
    Image.new("RGB", (32, 32), "white").save(photo, format="JPEG")
    with pytest.raises(OCRUnavailable, match=message):
        trich_xuat(photo.getvalue(), "photo.jpg")


@pytest.mark.parametrize("extension", ["heic", "heif"])
def test_ocr_heif_image(monkeypatch, extension, legacy_ocr):
    heif = pytest.importorskip("pillow_heif")
    image = BytesIO()
    heif.from_pillow(Image.new("RGB", (64, 64), "white")).save(image)
    monkeypatch.setattr(
        "app.services.ocr_service.subprocess.run",
        lambda command, **kwargs: CompletedProcess(command, 0, b"Contract"),
    )
    assert trich_xuat(image.getvalue(), f"photo.{extension}") == ("Contract", "ocr", None)
