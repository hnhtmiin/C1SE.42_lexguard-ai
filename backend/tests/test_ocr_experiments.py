"""OCR experiment regressions without external calls."""

from io import BytesIO

import pymupdf
import pytest
from PIL import Image, ImageDraw, ImageFont

from app.services.extraction_service import UnsupportedFileType, extract_contract
from app.services.ocr_fields import extract_values, finalize, money_in_words
from app.services.ocr_overlap import trim_overlap
from app.services.ocr_preprocessing import orientation_candidates, prepare_image
from app.services.ocr_service import OCRConfig, OCRResult, OCRUnavailable, read_page
from app.services.ocr_tesseract import recognize
from evaluate import distance, normalize


@pytest.mark.parametrize("clipped", [False, True])
def test_focus_removes_background_and_keeps_edge_text(clipped):
    photo = Image.new("L", (800, 600), 60)
    draw = ImageDraw.Draw(photo)
    draw.rectangle((100, 70, 699, 529), fill=245)
    draw.text((200, 10), "DESK LABEL 987654", fill=255, font=ImageFont.load_default(size=24))
    draw.rectangle((105, 75, 118, 96), fill=15)
    draw.rectangle((680, 500, 693, 525), fill=15)
    expected = photo.crop((100, 70, 700, 530))
    if clipped:
        photo = photo.crop((100, 0, 700, 600))
    page, = orientation_candidates(photo, {"paper-focus", "no-auto-orient"})
    assert page.size == expected.size
    assert page.tobytes() == expected.tobytes()


def test_focus_rectifies_trapezoid_and_preserves_internal_table():
    photo = Image.new("L", (800, 600), 40)
    draw = ImageDraw.Draw(photo)
    draw.polygon([(120, 60), (680, 85), (740, 540), (80, 510)], fill=235)
    draw.rectangle((320, 220, 350, 255), fill=0)
    page, = orientation_candidates(photo, {"paper-focus", "no-auto-orient"})
    assert 630 < page.width < 720 and 440 < page.height < 510
    assert page.getextrema()[0] == 0
    scan = Image.new("L", (800, 600), 245)
    ImageDraw.Draw(scan).rectangle((90, 65, 710, 540), outline=0, width=12)
    page, = orientation_candidates(scan, {"paper-focus"})
    assert page.tobytes() == scan.tobytes()


def test_retry_handles_out_of_order_boxes():
    from app.services.ocr_tesseract import Word, _crop

    words = [Word("B", 45, 160, 10, 20, 52), Word("A", 55, 10, 10, 20, 52)]
    assert _crop(Image.new("L", (200, 90)), words).width == 198


def test_auto_ocr_model_selection(monkeypatch, tmp_path):
    from app.core.config import settings
    from app.services import ocr_service

    monkeypatch.setattr(settings, "OCR_FEATURES", "auto")
    monkeypatch.setattr(settings, "OCR_LANGUAGE", "vie")
    monkeypatch.setattr(settings, "OCR_TESSDATA_BEST", str(tmp_path))
    monkeypatch.setattr(ocr_service.shutil, "which", lambda cmd: None)
    assert not ocr_service.configured_ocr().flags & ocr_service.ENGINE_FLAGS
    monkeypatch.setattr(ocr_service.shutil, "which", lambda cmd: "tesseract")
    assert {"scale", "page-retry"} <= ocr_service.configured_ocr().flags
    (tmp_path / "vie.traineddata").touch()
    flags = ocr_service.configured_ocr().flags
    assert {"best", "validate", "line-retry", "digit-retry", "paper-focus"} <= flags
    assert "numeric-cleanup" not in flags


@pytest.mark.parametrize("candidate", ["phải trả 500 đồng", "không phải trả 800 đồng"])
def test_retry_protects_negation_and_amount(candidate):
    from app.services.ocr_tesseract import Word, _choose_page

    original = [[Word("không phải trả 500 đồng", 45, 0, 0, 160, 20)]]
    alternate = [[Word(candidate, 98, 0, 0, 160, 20)]]
    warnings = []
    assert _choose_page(original, alternate, warnings) == original
    assert warnings


def test_auto_retry_recovers_empty_page(monkeypatch):
    modes = []

    def read(image, **kwargs):
        modes.append(kwargs["config"].split()[-1])
        if len(modes) == 1:
            return {"text": []}
        return dict(text=["Điều"], conf=[65], block_num=[1], par_num=[1], line_num=[1],
                    left=[1], top=[1], width=[50], height=[30])

    monkeypatch.setattr("pytesseract.image_to_data", read)
    monkeypatch.setattr("pytesseract.pytesseract.tesseract_cmd", "tesseract")
    result = recognize(Image.new("L", (200, 100), 255),
                       {"flags": ["page-retry", "validate"], "language": "vie", "command": "tesseract", "psm": 3})
    assert modes == ["3", "4"]
    assert result["text"] == "Điều"
    assert "Dòng 1" in result["warnings"][0]


def test_critical_metrics_do_not_ignore_unexpected_punctuation():
    assert normalize("Le\u0302 Duâ\u0309n\n  công việc") == "Lê Duẩn công việc"
    expected = extract_values("CCCD: 012345678901\nMST: 010 111 2222")
    actual = extract_values("CCCD: 01234567: 8901\nMST: 0101112222")
    assert expected["cccd"] != actual["cccd"]
    assert expected["mst"] == actual["mst"]
    assert distance(["a", "b"], ["b"]) == 1
    assert distance("đúng", "dung") == 2


def test_postprocessing_corrects_locally_and_marks_important_values():
    sample = (
        "CCCD: O1234567: 8901\nMST: 123\nSốtài khoản: 123456\n"
        "Ngày ký: 31/02/2026\n10.000.000 đồng (Bằng chữ: Mười hai triệu đồng)\n"
        "Tên: Ông Lê Duan"
    )
    text, issues = finalize(sample, {"spacing", "validate", "numeric-cleanup"})
    assert "CCCD: 012345678901" in text
    assert "Số tài khoản: 123456" in text
    assert "Lê Duan" in text
    assert len(issues) == 4
    assert money_in_words("Hai triệu một trăm hai mươi ba nghìn đồng chẵn") == 2_123_000


def test_geometry_and_adaptive_stages_save_only_via_debug_callback():
    image = Image.new("RGB", (420, 620), "#444444")
    draw = ImageDraw.Draw(image)
    draw.polygon([(30, 45), (382, 20), (396, 578), (43, 595)], fill="#e4e4e4")
    for y in range(100, 530, 25):
        draw.text((95, y), "LexGuard AI OCR", fill="#222222")
    snapshots = []
    result, _ = prepare_image(image, {"perspective", "deskew", "quality", "adaptive"},
                              lambda name, photo: snapshots.append((name, photo.size)))
    assert snapshots[0][0] == "00-gray"
    assert any(name == "01-paper" for name, _ in snapshots)
    assert snapshots[-1][0].endswith("adaptive")
    assert set(result.tobytes()) <= {0, 255}


@pytest.mark.parametrize("rotation", [Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_270])
def test_sideways_photo_without_exif_rotates_and_discards_background(rotation, monkeypatch):
    upright = Image.new("L", (960, 520), 45)
    draw = ImageDraw.Draw(upright)
    draw.rectangle((130, 0, 790, 519), fill=235)
    for y in range(28, 490, 38):
        draw.text((157, y), "DIEU KHOAN CUA HOP DONG LAO DONG", fill=26,
                  font=ImageFont.load_default(size=22))
    sideways = upright.transpose(rotation)

    assert len(orientation_candidates(upright, set())) == 1
    assert len(orientation_candidates(sideways, {"no-auto-orient"})) == 1
    views = orientation_candidates(sideways, set())
    assert len(views) == 2 and all(660 <= view.width < 800 for view in views)
    correct = views[int(rotation == Image.Transpose.ROTATE_90)].tobytes()

    def fake_read(image, _config, _debug):
        return OCRResult("Điều khoản của hợp đồng lao động" if image.tobytes() == correct else "e £ à 2 Z |")

    monkeypatch.setattr("app.services.ocr_service._read_prepared", fake_read)
    assert read_page(sideways, OCRConfig()).text == "Điều khoản của hợp đồng lao động"


def test_enhanced_uses_explicit_best_model_directory():
    with pytest.raises(OCRUnavailable, match="OCR_TESSDATA_BEST"):
        read_page(Image.new("L", (80, 80), 255), OCRConfig(flags=frozenset({"best"}), language="vie"))


def test_scanned_pdf_fallback_only_for_pages_without_text(monkeypatch):
    scanned = Image.new("L", (400, 500), 255)
    data = BytesIO()
    scanned.save(data, format="PNG")
    with pymupdf.open() as document:
        native = document.new_page()
        native.insert_text((50, 90), "Native PDF")
        photo = document.new_page()
        photo.insert_image(photo.rect, stream=data.getvalue())
        pdf = document.tobytes()
    calls = []

    def ocr(image, _):
        calls.append(image.size)
        return OCRResult("Trang quét", issues=["Dòng 1"])

    monkeypatch.setattr("app.services.extraction_service.read_page", ocr)
    assert extract_contract(pdf, "scan.pdf", OCRConfig()).method == "pdf"
    assert calls == []
    result = extract_contract(pdf, "scan.pdf", OCRConfig(flags=frozenset({"pdf-raster"})))
    assert result.method == "ocr" and "Native PDF" in result.text and "Trang quét" in result.text
    assert result.issues == ["Trang 2 · Dòng 1"]
    assert len(calls) == 1


def test_photo_scan_mode_accepts_image_pdf_and_rejects_native_pdf(monkeypatch):
    photo = BytesIO()
    Image.new("L", (500, 400), 255).save(photo, format="PNG")
    monkeypatch.setattr(
        "app.services.extraction_service.read_page", lambda *_: OCRResult("Nội dung ảnh"),
    )
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_image(page.rect, stream=photo.getvalue())
        result = extract_contract(document.tobytes(), "contract-scan.pdf", OCRConfig(), photo_scan=True)
        assert result.method == "ocr" and result.text == "Nội dung ảnh"

        page.insert_text((50, 90), "Native text")
        with pytest.raises(UnsupportedFileType):
            extract_contract(document.tobytes(), "contract-scan.pdf", OCRConfig(), photo_scan=True)


def test_photo_pdf_removes_only_boundary_overlap(monkeypatch):
    previous = (
        "Điều 1. Thông tin các bên\nQuyền và nghĩa vụ thực hiện theo hợp đồng lao động\n"
        "Mọi thay đổi phải được lập thành văn bản."
    )
    current = (
        "Quyen va nghia vu thuc hien theo hop dong lao dong\n"
        "Mọi thay đổi phải được lập thành văn bản.\nĐiều 2. Thời hạn\n"
        "Mọi thay đổi phải được lập thành văn bản."
    )
    cleaned = "Điều 2. Thời hạn\nMọi thay đổi phải được lập thành văn bản."
    cfg = OCRConfig(flags=frozenset({"pdf-raster"}))
    with pymupdf.open() as document:
        for _ in range(2):
            document.new_page()
        pdf = document.tobytes()

    for filename, expected in (("contract-scan.pdf", cleaned), ("source.pdf", current)):
        results = iter((OCRResult(previous), OCRResult(current)))
        monkeypatch.setattr("app.services.extraction_service.read_page", lambda *_: next(results))
        result = extract_contract(pdf, filename, cfg)
        assert result.text == previous + "\n" + expected
        assert result.issues == []


def test_overlap_keeps_conflicting_number_and_preserves_unrelated_text():
    previous = (
        "Nửa đầu của hợp đồng\nSố tiền là 1.100.000 đồng\n"
        "Người lao động được trả vào ngày cuối tháng\nMọi thay đổi phải lập thành văn bản"
    )
    current = (
        "Số tiền là 1.200.000 đồng\nNguoi lao dong duoc tra vao ngay cuoi thang\n"
        "Mọi thay đổi phải lập thành văn bản\nĐiều khoản mới"
    )
    assert trim_overlap(previous, current) == ("Số tiền là 1.200.000 đồng\nĐiều khoản mới", True)
    current = "Mọi thay đổi phải lập thành văn bản\nĐiều khoản mới"
    assert trim_overlap(previous, current) == (current, False)


def test_overlap_preserves_changed_clause_wording():
    before = (
        "Hai bên thống nhất ký hợp đồng lao động\n"
        "Người lao động được trả tiền theo thỏa thuận\n"
        "Mọi thay đổi phải được lập thành văn bản"
    )
    after = before.replace("được trả tiền", "không được trả tiền") + "\nĐiều khoản mới"
    assert trim_overlap(before, after) == ("Người lao động không được trả tiền theo thỏa thuận\nĐiều khoản mới", False)


def test_digit_retry_flags_disagreement_without_replacing_valid_number(monkeypatch):
    def tsv(texts):
        return {
            "text": texts, "conf": [93] * len(texts), "block_num": [1] * len(texts),
            "par_num": [1] * len(texts), "line_num": [1] * len(texts),
            "left": [i * 80 for i in range(len(texts))], "top": [10] * len(texts),
            "width": [70] * len(texts), "height": [20] * len(texts),
        }

    def image_to_data(image, **kwargs):
        if "whitelist" in kwargs["config"]:
            return tsv(["012345678902"])
        return tsv(["CCCD:", "012345678901"])

    monkeypatch.setattr("pytesseract.image_to_data", image_to_data)
    monkeypatch.setattr("pytesseract.pytesseract.tesseract_cmd", "tesseract")
    result = recognize(Image.new("L", (300, 90), 255),
                       {"flags": ["digit-retry"], "language": "vie", "command": "tesseract", "psm": 4})
    assert result == {"text": "CCCD: 012345678901", "reread": [1]}

