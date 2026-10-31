"""Kiểm thử chunker.py: tách văn bản luật thô thành từng Điều đúng, không dính bẫy."""
import json
import re
from pathlib import Path

import pytest

from app.rag.chunker import chunk_law_text

# Văn bản mẫu tự gõ tay — cố tình chứa đủ các ca khó:
#   - Điều 1 nằm TRƯỚC mọi Chương (chưa có chapter)
#   - Điều 24, 26, 28, 29, 62: tiêu đề nằm chung dòng với "Điều N."
#   - Điều 25: chứa câu "...theo quy định tại Điều 24..." Ở GIỮA nội dung — bẫy chính
#   - Điều 25: có nhiều khoản con (1, 2) — phải giữ chung 1 chunk
#   - Điều 27: tiêu đề nằm ở DÒNG RIÊNG, không chung dòng với "Điều 27"
#   - Dòng "Mục 2. ..." chen giữa Điều 27 và Điều 28 — không được dính vào content Điều nào
#   - Điều 62 nằm ở Chương IV (đổi chương giữa chừng)
SAMPLE_TEXT = """Điều 1. Phạm vi điều chỉnh

Bộ luật này quy định tiêu chuẩn lao động.

Chương III
HỢP ĐỒNG LAO ĐỘNG

Điều 24. Thử việc

1. Người sử dụng lao động và người lao động có thể thỏa thuận nội dung thử việc.

2. Nội dung chủ yếu của hợp đồng thử việc gồm thời gian thử việc.

Điều 25. Thời gian thử việc

Thời gian thử việc do hai bên thỏa thuận, thực hiện theo quy định tại Điều 24 của Bộ luật này và bảo đảm điều kiện sau đây:

1. Không quá 180 ngày đối với công việc của người quản lý doanh nghiệp;

2. Không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn từ cao đẳng trở lên.

Điều 26. Tiền lương thử việc

Tiền lương của người lao động trong thời gian thử việc do hai bên thỏa thuận nhưng ít nhất phải bằng 85% mức lương của công việc đó.

Điều 27
Kết thúc thời gian thử việc

Khi kết thúc thời gian thử việc, người sử dụng lao động phải thông báo kết quả thử việc cho người lao động.

Mục 2. THỰC HIỆN HỢP ĐỒNG LAO ĐỘNG

Điều 28. Thực hiện công việc theo hợp đồng lao động

Công việc theo hợp đồng lao động phải do người lao động đã giao kết hợp đồng thực hiện.

Điều 29. Chuyển người lao động làm công việc khác

1. Khi gặp khó khăn đột xuất do thiên tai, hỏa hoạn thì được quyền tạm thời chuyển người lao động.

2. Khi tạm thời chuyển người lao động, phải báo trước ít nhất 03 ngày làm việc.

Chương IV
HỌC NGHỀ, ĐÀO TẠO

Điều 62. Hợp đồng đào tạo nghề

Hai bên phải ký kết hợp đồng đào tạo nghề trong trường hợp người lao động được đào tạo nâng cao trình độ.
"""


def test_so_luong_dieu_dung():
    """9 Điều mẫu -> ra dung 9 chunk, khong thua khong thieu."""
    chunks = chunk_law_text(SAMPLE_TEXT)
    so_dieu = [c["article_no"] for c in chunks]
    assert so_dieu == [1, 24, 25, 26, 27, 28, 29, 62]


def test_bay_dieu_giua_cau_khong_bi_cat_doi():
    """Cau 'theo quy dinh tai Dieu 24' NAM GIUA content Dieu 25 -> khong duoc tao chunk moi."""
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_25 = next(c for c in chunks if c["article_no"] == 25)
    assert "theo quy định tại Điều 24" in dieu_25["content"]
    # Dieu 25 phai la MOT chunk duy nhat, khong bi tach lam hai
    so_lan_dieu_25 = sum(1 for c in chunks if c["article_no"] == 25)
    assert so_lan_dieu_25 == 1


def test_tieu_de_tach_sach_khong_dinh_so_dieu():
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_24 = next(c for c in chunks if c["article_no"] == 24)
    assert dieu_24["title"] == "Thử việc"
    assert "Điều" not in dieu_24["title"]


def test_tieu_de_nam_dong_rieng_van_tach_dung():
    """Dieu 27: so Dieu va tieu de nam o hai dong khac nhau."""
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_27 = next(c for c in chunks if c["article_no"] == 27)
    assert dieu_27["title"] == "Kết thúc thời gian thử việc"
    assert "thông báo kết quả thử việc" in dieu_27["content"]


def test_content_khong_mat_dong_dau():
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_26 = next(c for c in chunks if c["article_no"] == 26)
    assert dieu_26["content"].startswith("Tiền lương của người lao động")


def test_nhieu_khoan_con_giu_chung_mot_chunk():
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_24 = next(c for c in chunks if c["article_no"] == 24)
    assert "1. Người sử dụng lao động" in dieu_24["content"]
    assert "2. Nội dung chủ yếu" in dieu_24["content"]


def test_dieu_truoc_moi_chuong_khong_co_chapter():
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_1 = next(c for c in chunks if c["article_no"] == 1)
    assert dieu_1["chapter"] == ""


def test_chapter_gan_dung_theo_tung_dieu():
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_25 = next(c for c in chunks if c["article_no"] == 25)
    dieu_62 = next(c for c in chunks if c["article_no"] == 62)
    assert dieu_25["chapter"] == "Chương III"
    assert dieu_62["chapter"] == "Chương IV"


def test_dong_muc_khong_dinh_vao_content_dieu_nao():
    """Bay da tung gap that trong file JSON: dong 'Muc 2. ...' bi dinh nham vao Dieu truoc no."""
    chunks = chunk_law_text(SAMPLE_TEXT)
    dieu_27 = next(c for c in chunks if c["article_no"] == 27)
    dieu_28 = next(c for c in chunks if c["article_no"] == 28)
    assert "Mục" not in dieu_27["content"]
    assert "Mục" not in dieu_28["content"]


# ---------- Kiểm tra vòng lặp ngược trên dữ liệu luật THẬT (V2) ----------

_REAL_LAW_PATH = Path(__file__).resolve().parents[2] / "data" / "laws" / "labor_code_2019.json"


def _rebuild_raw_text(articles: list[dict]) -> str:
    """Ghep nguoc du lieu JSON da co san (chapter/article_number/title/content)
    thanh mot khoi van ban tho, gia lap dung dinh dang mot file luat thuc te —
    de kiem tra chunker co tach lai DUNG so luong Dieu nhu ban goc hay khong."""
    lines: list[str] = []
    chapter_truoc = None
    for art in articles:
        if art["chapter"] != chapter_truoc:
            lines.append(art["chapter"])
            lines.append("")
            chapter_truoc = art["chapter"]
        lines.append(f"{art['article_number']}. {art['title']}")
        lines.append("")
        lines.append(art["content"])
        lines.append("")
    return "\n".join(lines)


@pytest.mark.skipif(not _REAL_LAW_PATH.exists(), reason="Chưa có data/laws/labor_code_2019.json")
def test_chunker_tren_du_lieu_luat_that():
    with open(_REAL_LAW_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_text = _rebuild_raw_text(data["articles"])
    chunks = chunk_law_text(raw_text)

    # So chunk phai khop dung so phan tu trong mang articles cua V2
    assert len(chunks) == len(data["articles"])

    # File that (V2) chua co san article_no -> tu tach so tu article_number de doi chieu,
    # dung nhu cach chunker.py tu lam (article_no khong phai truong bat buoc phai co san)
    goc_theo_so = {
        int(re.search(r"\d+", a["article_number"]).group()): a for a in data["articles"]
    }
    for c in chunks:
        goc = goc_theo_so[c["article_no"]]
        assert c["article_number"] == goc["article_number"]
        assert c["title"] == goc["title"]
