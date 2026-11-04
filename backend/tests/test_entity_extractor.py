"""Test cho app/rag/entity_extractor.py (B2).

Chạy từ thư mục backend/:
    .venv/bin/python -m pytest tests/test_entity_extractor.py -v

Cấu trúc file:
  1. Nhóm ca bắt buộc theo checklist B2 (4 ca).
  2. Nhóm ca biên: những chỗ regex dễ sai, đã phân tích ở G3.
  3. Các ca đã cải tiến ở G2 (trước là xfail): liệt kê Điều, dẫn chiếu chéo luật.
  4. Test trên dữ liệu thật labor_code_2019.json (tự bỏ qua nếu chưa cấu hình).
"""
import json
import re
import sys
from pathlib import Path

import pytest

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))


from app.rag.entity_extractor import extract_entities as tim_dan_chieu


# ═══════════════════════════════════════════════════════════════
# 1. CÁC CA BẮT BUỘC THEO CHECKLIST B2
# ═══════════════════════════════════════════════════════════════

def test_dan_chieu_mot_dieu():
    content = "Thử việc thực hiện theo quy định tại Điều 24 của Bộ luật này."
    assert tim_dan_chieu(content, 25) == [24]


def test_dan_chieu_nhieu_dieu_trong_mot_cau_noi_bang_va():
    content = "áp dụng quy định tại Điều 24 và Điều 25 của Bộ luật này"
    assert tim_dan_chieu(content, 30) == [24, 25]


def test_dan_chieu_nhieu_dieu_kem_khoan():
    # Mẫu câu trong checklist B1: phải bắt cả hai số, không chỉ số đầu
    content = "theo quy định tại khoản 1 Điều 149, khoản 2 Điều 151"
    assert tim_dan_chieu(content, 30) == [149, 151]


def test_khong_dan_chieu_dieu_nao():
    content = "Người lao động có quyền làm việc, tự do lựa chọn việc làm."
    assert tim_dan_chieu(content, 25) == []


def test_chuoi_rong():
    assert tim_dan_chieu("", 25) == []


def test_tu_tro_ve_chinh_minh():
    content = "Điều 25 quy định về thời gian thử việc."
    assert tim_dan_chieu(content, 25) == []


def test_tu_tro_bi_bo_nhung_dan_chieu_khac_van_giu():
    content = "Điều 25 áp dụng cùng quy định tại Điều 24 và Điều 25."
    assert tim_dan_chieu(content, 25) == [24]


# ═══════════════════════════════════════════════════════════════
# 2. CÁC CA BIÊN: chỗ regex dễ sai
# ═══════════════════════════════════════════════════════════════

def test_khong_lay_so_cua_khoan():
    # Số 1 của "khoản 1" không có chữ "Điều" đứng trước nên không được bắt
    assert tim_dan_chieu("theo khoản 1 Điều 24", 30) == [24]


def test_khong_lay_so_cua_diem_hay_khoan_khi_khong_co_dieu():
    assert tim_dan_chieu("theo khoản 2 và điểm a khoản 3", 30) == []


def test_bo_trung_giu_thu_tu_xuat_hien():
    content = "Điều 24 ... Điều 30 ... Điều 24"
    assert tim_dan_chieu(content, 25) == [24, 30]


def test_ket_qua_la_list_int():
    kq = tim_dan_chieu("Điều 24 và Điều 30", 25)
    assert isinstance(kq, list)
    assert all(isinstance(n, int) for n in kq)


def test_so_nhieu_chu_so_khong_bi_cat():
    # \d+ tham lam: "Điều 240" phải ra 240, không phải 24
    assert tim_dan_chieu("theo Điều 240", 25) == [240]


def test_tu_tro_phai_so_sanh_theo_so_khong_theo_chuoi():
    # Nếu quên ép int, '25' != 25 sẽ luôn đúng và Điều 25 lọt qua
    assert 25 not in tim_dan_chieu("Điều 25 và Điều 26", 25)


def test_xuong_dong_giua_chu_dieu_va_so():
    assert tim_dan_chieu("quy định tại Điều\n24", 25) == [24]


def test_chu_dieu_viet_thuong_khong_phai_dan_chieu():
    # "điều kiện", "điều này" (viết thường) không được khớp
    assert tim_dan_chieu("theo điều kiện lao động, điều này không áp dụng", 25) == []


def test_ten_dieu_tu_khop_khong_duoc_tinh():
    # Tiêu đề chính nó nằm trong content (nếu có) bị loại nhờ bước bỏ tự trỏ
    content = "Điều 5. Giải thích từ ngữ\nTheo Điều 3 của Bộ luật này"
    assert tim_dan_chieu(content, 5) == [3]


# ═══════════════════════════════════════════════════════════════
# 3. CÁC CA ĐÃ CẢI TIẾN (trước là xfail): liệt kê Điều, dẫn chiếu chéo luật
# ═══════════════════════════════════════════════════════════════

def test_liet_ke_dieu_bang_dau_phay():
    assert tim_dan_chieu("các Điều 24, 25 và 26", 30) == [24, 25, 26]


def test_khong_mo_rong_khoang_dieu():
    # shortcut: chỉ bắt "Điều 10" và "Điều 12", không mở rộng khoảng
    # "từ Điều 10 đến Điều 12"; khi nào dữ liệu thật có mẫu này thì mới làm.
    assert tim_dan_chieu("từ Điều 10 đến Điều 12", 30) == [10, 12]


def test_dan_chieu_luat_khac_bi_bo():
    assert tim_dan_chieu("theo Điều 10 của Bộ luật Dân sự", 30) == []


def test_chinh_luat_goi_ten_day_du_van_giu():
    # "của Bộ luật Lao động" là chính luật đang xét, chỉ khác cách gọi → vẫn phải giữ
    assert tim_dan_chieu("theo Điều 24 của Bộ luật Lao động", 30, "Bộ luật Lao động 2019") == [24]


def test_luat_khac_bi_bo_khi_biet_ten_luat():
    assert tim_dan_chieu(
        "khoản 5 Điều 328 của Bộ luật Tố tụng hình sự", 34, "Bộ luật Lao động 2019"
    ) == []


# ═══════════════════════════════════════════════════════════════
# 4. DỮ LIỆU THẬT: labor_code_2019.json
# ═══════════════════════════════════════════════════════════════

# Đường dẫn: data/scripts/ -> parents[2] = thư mục gốc repo
DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "laws" / "labor_code_2019.json"

# Tên trường trong file JSON thật (kiểm tra ngày 04/10/2026)
TRUONG_NOI_DUNG = "content"            # text nội dung của Điều
TRUONG_SO_DIEU = "article_number"      # dạng "Điều 13", phải parse lấy số ra


def _ten_luat_that() -> str:
    """Tên luật trong file JSON — test chạy giống production (graph_builder có truyền ten_luat)."""
    if not DATA_FILE.is_file():
        return ""
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return data.get("title", "") if isinstance(data, dict) else ""


def lay_so_dieu(dieu: dict) -> int:
    """Lấy số Điều ra khỏi trường 'article_number' (dạng 'Điều 13')."""
    return int(re.search(r"\d+", dieu[TRUONG_SO_DIEU]).group())


# Các ca đã kiểm tay trên dữ liệu thật. Mỗi ca gồm:
#   (số Điều hiện tại, đoạn content copy nguyên vẹn từ file, kết quả đã xác nhận)
# Một số Điều dẫn đến Điều nằm trong file (18, 21, 36, 44, 99, 34),
# một số dẫn ra ngoài file (145, 149, 162, 177) — cả hai loại đều hợp lệ.
CA_THAT_DA_KIEM_TAY: list[tuple[int, str, list[int]]] = [
    (
        14,
        "trừ trường hợp quy định tại khoản 2 Điều 18, điểm a khoản 1 Điều 145 và khoản 1 Điều 162 của Bộ luật này",
        [18, 145, 162],
    ),
    (
        20,
        "quy định tại khoản 1 Điều 149, khoản 2 Điều 151 và khoản 4 Điều 177 của Bộ luật này",
        [149, 151, 177],
    ),
    (
        24,
        "và nội dung quy định tại các điểm a, b, c, đ, g và h khoản 1 Điều 21 của Bộ luật này",
        [21],
    ),
    (
        29,
        "trả lương ngừng việc theo quy định tại Điều 99 của Bộ luật này",
        [99],
    ),
    (
        37,
        "trừ trường hợp quy định tại điểm b khoản 1 Điều 36 của Bộ luật này",
        [36],
    ),
    (
        41,
        "vi phạm quy định về thời hạn báo trước quy định tại khoản 2 Điều 36 của Bộ luật này",
        [36],
    ),
    (
        42,
        "phải xây dựng và thực hiện phương án sử dụng lao động theo quy định tại Điều 44 của Bộ luật này",
        [44],
    ),
    (
        46,
        "chấm dứt theo quy định tại các khoản 1, 2, 3, 4, 6, 7, 9 và 10 Điều 34 của Bộ luật này",
        [34],
    ),
]


@pytest.mark.parametrize("so_dieu, content, ky_vong", CA_THAT_DA_KIEM_TAY)
def test_ca_that_da_kiem_tay_o_g3(so_dieu, content, ky_vong):
    assert tim_dan_chieu(content, so_dieu) == ky_vong


@pytest.fixture(scope="module")
def cac_dieu():
    if not DATA_FILE.is_file():
        pytest.skip(f"Chưa có {DATA_FILE}")
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        # file JSON bọc ngoài bằng dict metadata: lấy danh sách Điều
        data = data.get("articles")
        if data is None:
            data = next((v for v in data.values() if isinstance(v, list)), [])
    if not data or TRUONG_NOI_DUNG not in data[0] or TRUONG_SO_DIEU not in data[0]:
        pytest.skip("Sửa TRUONG_NOI_DUNG / TRUONG_SO_DIEU cho khớp file JSON thật")
    return data


@pytest.fixture(scope="module")
def cac_dieu_theo_so(cac_dieu):
    """Map: số Điều -> nội dung (để đối chiếu snippet ở ca kiểm tay)."""
    return {lay_so_dieu(d): d[TRUONG_NOI_DUNG] for d in cac_dieu}


def test_bat_bien_tren_toan_bo_dieu_that(cac_dieu):
    """Chạy hàm trên MỌI Điều thật, kiểm các bất biến không phụ thuộc nội dung."""
    co_it_nhat_mot_dan_chieu = False
    for dieu in cac_dieu:
        so = lay_so_dieu(dieu)
        kq = tim_dan_chieu(dieu[TRUONG_NOI_DUNG], so)
        assert all(isinstance(n, int) for n in kq), f"Điều {so}: có phần tử không phải int"
        assert so not in kq, f"Điều {so}: tự trỏ về chính mình"
        assert len(kq) == len(set(kq)), f"Điều {so}: có số trùng"
        if kq:
            co_it_nhat_mot_dan_chieu = True
    # Nếu mọi Điều đều rỗng thì nhiều khả năng sai tên trường nội dung
    assert co_it_nhat_mot_dan_chieu, "Không Điều nào có dẫn chiếu: kiểm tra TRUONG_NOI_DUNG"


def test_so_dieu_trong_file_goi_dan_chiau_de_so_dau(cac_dieu):
    """Đối chiếu file: mỗi số trong kết quả phải khớp số 'Điều N' thật sự có mặt,
    hoặc là thành viên của danh sách mở đầu bằng 'Điều' (vd 'các điều 35, 36 và 37')."""
    for dieu in cac_dieu:
        so = lay_so_dieu(dieu)
        content = dieu[TRUONG_NOI_DUNG]
        kq = tim_dan_chieu(content, so)
        for n in kq:
            # IGNORECASE: extractor bắt cả 'điều 35' viết thường (Điều 39 thật)
            assert re.search(rf"\bĐiều\s+[\d\s,và]*{n}\b", content, re.IGNORECASE), (
                f"Điều {so}: kết quả có {n} nhưng nội dung không chứa 'Điều ... {n}'"
            )


@pytest.mark.parametrize("so_dieu, content, ky_vong", CA_THAT_DA_KIEM_TAY)
def test_ca_kiem_tay_lay_tu_file_that(cac_dieu_theo_so, so_dieu, content, ky_vong):
    """Đối chiếu file: snippet trong ca kiểm tay phải đúng y nguyên nội dung file,
    phòng trường hợp sao chép tay bị sửa chữ mà test parametrize tự qua."""
    noi_dung_file = cac_dieu_theo_so[so_dieu]
    assert content in noi_dung_file, (
        f"Snippet của Điều {so_dieu} trong CA_THAT_DA_KIEM_TAY "
        f"không khớp nội dung trong {DATA_FILE.name}"
    )


def test_ket_quo_cac_dieu_co_dan_chieu_khop_kiem_tay(cac_dieu):
    """Đối chiếu file: số lượng Điều có dẫn chiếu phải khớp ca đã kiểm tay
    (chống trường hợp quên thêm Điều mới dẫn chiếu sau này)."""
    co_dan_chieu = [
        (
            lay_so_dieu(d),
            tim_dan_chieu(d[TRUONG_NOI_DUNG], lay_so_dieu(d), _ten_luat_that()),
        )
        for d in cac_dieu
    ]
    co_dan_chieu = [(so, kq) for so, kq in co_dan_chieu if kq]
    # Điều 39 viết 'các điều 35, 36 và 37' (viết thường, liệt kê) → đã bắt cả 3 số.
    # Điều 34 nhắc 'Điều 328 của Bộ luật Tố tụng hình sự' → bị bỏ (khác luật đang xét).
    ky_vong = {
        14: [18, 145, 162],
        20: [149, 151, 177],
        24: [21],
        29: [99],
        30: [138],
        34: [177, 35, 36, 42, 43, 156],
        35: [29, 97, 138, 169, 16],
        36: [31, 169, 16],
        37: [36],
        39: [35, 36, 37],
        40: [62],
        41: [36, 46],
        42: [44, 47],
        43: [44, 47],
        45: [34],
        46: [34, 36],
        47: [34],
    }
    assert dict(co_dan_chieu) == ky_vong, (
        f"Tập/hạng dẫn chiếu trên file không khớp kỳ vọng:\n"
        f"thực tế: {sorted(co_dan_chieu)}"
    )


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))