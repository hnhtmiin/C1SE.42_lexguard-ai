"""Kiểm thử legal_repository (task V1)."""
import pytest

from app.rag.chunk_id import ma_dieu
from app.repositories.legal_repository import _loc_ma_hop_le, lay_dieu_theo_ids

ID_25 = str(ma_dieu("45/2019/QH14", "Điều 25"))
ID_474 = str(ma_dieu("91/2015/QH13", "Điều 474"))
ID_KHONG_TON_TAI = "00000000-0000-0000-0000-00000000dead"


def test_loc_ma_bo_chuoi_khong_phai_uuid_va_bo_trung():
    kq = _loc_ma_hop_le(["khong-phai-uuid", ID_25, "", ID_25, None])
    assert [str(u) for u in kq] == [ID_25]


def test_danh_sach_rong_hoac_toan_ma_sai_khong_cham_database():
    # không có mã hợp lệ → trả {} ngay, không mở kết nối (chạy được khi tắt Docker)
    assert lay_dieu_theo_ids([]) == {}
    assert lay_dieu_theo_ids(["abc", "xyz"]) == {}


@pytest.mark.integration
def test_lay_dung_noi_dung_va_ten_luat_cua_ca_hai_bo_luat():
    from sqlalchemy.exc import OperationalError

    try:
        kq = lay_dieu_theo_ids([ID_25, ID_474, ID_KHONG_TON_TAI, "ma-gia"])
    except OperationalError:
        pytest.skip("PostgreSQL chưa chạy — docker compose up -d trước đã")
    if not kq:
        pytest.skip("DB chưa có dữ liệu luật — chạy load_laws.py trước")
    assert set(kq) == {ID_25, ID_474}  # mã không tồn tại / mã giả bị bỏ qua
    assert kq[ID_25]["article_number"] == "Điều 25"
    assert kq[ID_25]["law_type"] == "labor" and "Lao động" in kq[ID_25]["law"]
    assert kq[ID_474]["law_type"] == "civil" and kq[ID_474]["title"] == "Thời hạn thuê"
    assert kq[ID_474]["content"]
