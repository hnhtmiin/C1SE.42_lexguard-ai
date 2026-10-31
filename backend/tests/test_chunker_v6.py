"""Kiểm thử V6: các lỗi chunker đã tái hiện + kiểm tra/dựng JSON luật. Không cần Docker."""
import json
import re
import unicodedata
from pathlib import Path

import pytest

from app.rag.chunker import chunk_law_text
from app.rag.law_json import kiem_tra_chunks, loc_khoang_dieu, tao_json_luat

_GOC = """Chương I
QUY ĐỊNH CHUNG

Điều 1. Phạm vi
Nội dung 1.

Điều 2. Đối tượng
Nội dung 2.
"""


def _so(chunks):
    return [c["article_number"] for c in chunks]


# ---------- Mỗi lỗi đã tái hiện: 1 test ----------


def test_unicode_to_hop_nfd_van_tach_duoc():
    assert _so(chunk_law_text(unicodedata.normalize("NFD", _GOC))) == ["Điều 1", "Điều 2"]


def test_thut_dau_dong_va_nbsp_van_tach_duoc():
    thut = "\n".join(("  \xa0" + l if l else l) for l in _GOC.splitlines())
    ch = chunk_law_text(thut)
    assert _so(ch) == ["Điều 1", "Điều 2"] and ch[0]["chapter"] == "Chương I"


def test_chuong_viet_hoa_va_tieu_de_cung_dong_chuan_hoa_ve_so_la_ma():
    ch = chunk_law_text(_GOC.replace("Chương I\nQUY ĐỊNH CHUNG", "CHƯƠNG I QUY ĐỊNH CHUNG"))
    assert ch[0]["chapter"] == "Chương I" and ch[1]["chapter"] == "Chương I"


@pytest.mark.parametrize("dong", ["Mục 3\nHỢP ĐỒNG THUÊ", "Mục 3: HỢP ĐỒNG THUÊ", "Phần thứ hai\nQUYỀN SỞ HỮU", "Tiểu mục 1\nX"])
def test_tieu_de_phan_muc_khong_dinh_vao_dieu_truoc(dong):
    ch = chunk_law_text(_GOC.replace("Điều 2. Đối tượng", f"{dong}\n\nĐiều 2. Đối tượng"))
    assert ch[0]["content"] == "Nội dung 1." and _so(ch) == ["Điều 1", "Điều 2"]


def test_chan_van_ban_khong_dinh_vao_dieu_cuoi():
    ch = chunk_law_text(_GOC + "\nBộ luật này được Quốc hội nước Cộng hòa xã hội chủ nghĩa Việt Nam thông qua ngày 20/11/2019.\n\nCHỦ TỊCH QUỐC HỘI\n(chữ ký)\n")
    assert ch[-1]["content"] == "Nội dung 2."


def test_dieu_hai_cham_va_dieu_bo_sung_2a():
    ch = chunk_law_text(_GOC + "\nĐiều 2a: Điều bổ sung\nNội dung 2a.\n")
    assert ch[-1]["article_number"] == "Điều 2a" and ch[-1]["article_no"] == 2 and ch[-1]["title"] == "Điều bổ sung"


def test_dong_ngat_cung_khong_tao_dieu_gia():
    van_ban = ("Chương XVI\nHỢP ĐỒNG THÔNG DỤNG\n\nĐiều 473. Tiêu đề B\n\nNội dung điều B, thực hiện theo quy định tại\n"
               "Điều 400 của Bộ luật này.\n\nĐiều 474. Tiêu đề C\n\nNội dung điều C.\n")
    ch = chunk_law_text(van_ban)
    assert _so(ch) == ["Điều 473", "Điều 474"]
    assert ch[0]["content"].endswith("Điều 400 của Bộ luật này.")


def test_tieu_de_o_dong_rieng_chay_dung_nhanh_rieng():
    ch = chunk_law_text("Chương III\n\nĐiều 27\nKết thúc thời gian thử việc\n\nKhi kết thúc thời gian thử việc ...\n")
    assert ch[0]["title"] == "Kết thúc thời gian thử việc" and ch[0]["content"].startswith("Khi kết thúc")


# ---------- Nghiệm thu: 45 Điều đã soát tay, viết lại thành văn bản "bẩn" như bản copy thật ----------

_JSON_LAO_DONG = Path(__file__).resolve().parents[2] / "data" / "laws" / "labor_code_2019.json"


def _gon(s):
    return re.sub(r"\s+", " ", s).strip()


@pytest.mark.skipif(not _JSON_LAO_DONG.exists(), reason="Chưa có labor_code_2019.json")
def test_nghiem_thu_45_dieu_tu_van_ban_ban_khop_tung_chu():
    goc = json.loads(_JSON_LAO_DONG.read_text(encoding="utf-8"))["articles"]
    dong, chuong_truoc = ["QUỐC HỘI", "BỘ LUẬT LAO ĐỘNG", ""], None
    for i, a in enumerate(goc):
        if a["chapter"] != chuong_truoc:
            dong += [a["chapter"].upper() + " TÊN CHƯƠNG", ""]  # "CHƯƠNG III TÊN CHƯƠNG"
            chuong_truoc = a["chapter"]
        if i % 7 == 3:
            dong += ["Mục 2", "TÊN MỤC", ""]  # tiêu đề mục kiểu không dấu chấm
        dong += [f"\xa0 {a['article_number']}. {a['title']}", ""] + ["  " + l for l in a["content"].split("\n")] + [""]
    dong += ["Bộ luật này được Quốc hội nước Cộng hòa xã hội chủ nghĩa Việt Nam khóa XIV thông qua.", "CHỦ TỊCH QUỐC HỘI"]
    ch = chunk_law_text(unicodedata.normalize("NFD", "\n".join(dong)))

    assert len(ch) == len(goc)
    for c, a in zip(ch, goc):
        assert (c["article_number"], c["chapter"], c["title"]) == (a["article_number"], a["chapter"], a["title"])
        assert _gon(c["content"]) == _gon(unicodedata.normalize("NFC", a["content"]))
    assert kiem_tra_chunks(ch)[0] == []


# ---------- law_json: kiểm tra + dựng JSON ----------


def _c(no, content="x", title="T", chapter="Chương I", so=None):
    return {"chapter": chapter, "article_number": so or f"Điều {no}", "article_no": no, "title": title, "content": content}


def test_kiem_tra_bat_loi():
    assert kiem_tra_chunks([])[0]
    loi, _ = kiem_tra_chunks([_c(1), _c(2, content=""), _c(2), _c(1, so="Điều 1b")], expect_count=10)
    van_ban = " | ".join(loi)
    for chu in ("content rỗng", "trùng số", "số Điều giảm", "kỳ vọng 10"):
        assert chu in van_ban


def test_kiem_tra_canh_bao_khong_chan_ghi_file():
    loi, cb = kiem_tra_chunks([_c(1), _c(5, content="x\nMục 2 ABC"), _c(6, chapter="")])
    assert loi == [] and len(cb) == 3  # nhảy số, dòng giống Mục, thiếu chapter


def test_loc_khoang_va_dung_json_dung_dinh_dang_load_laws():
    ch = loc_khoang_dieu([_c(n) for n in range(470, 485)], 472, 482)
    assert [c["article_no"] for c in ch] == list(range(472, 483))
    j = tao_json_luat(ch, title="BLDS", law_type="civil", version="91/2015/QH13", effective_date=None, source=None)
    assert set(j) == {"title", "law_type", "version", "effective_date", "source", "articles"}
    assert set(j["articles"][0]) == {"chapter", "article_number", "article_no", "title", "content"}
    with pytest.raises(ValueError):
        tao_json_luat(ch, title="x", law_type="housing", version="v", effective_date=None, source=None)


# ---------- Lỗi tìm thấy khi review lại (31/10) ----------


def test_dong_noi_dung_muc_dich_khong_bi_coi_la_tieu_de_muc():
    """Trước: 'Mục đích thuê…' khớp regex tiêu đề 'Mục' → mất phần nội dung phía sau."""
    vb = "Chương XVI\n\nĐiều 480. Nghĩa vụ\n\nDòng đầu.\nMục đích thuê là để ở.\nKhoản cuối.\n"
    assert chunk_law_text(vb)[0]["content"] == "Dòng đầu.\nMục đích thuê là để ở.\nKhoản cuối."
    # tiêu đề Mục thật (có số / số La Mã) vẫn bị bỏ
    assert chunk_law_text(vb.replace("Mục đích thuê là để ở.", "Mục IV\nTÊN MỤC"))[0]["content"] == "Dòng đầu."


def test_ocr_dinh_chu_sau_so_dieu_khong_lam_mat_dieu():
    """Trước: 'Điều 25Thời gian…' → hậu tố 't' + 'hời gian' (chữ thường) → bị bỏ như dòng ngắt → 0 chunk."""
    ch = chunk_law_text("Chương III\n\nĐiều 25Thời gian thử việc\nNội dung.\n")
    assert [(c["article_number"], c["title"]) for c in ch] == [("Điều 25", "Thời gian thử việc")]
