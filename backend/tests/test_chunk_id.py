"""Kiểm thử chunk_id tất định (task C1) — không cần database."""
import unicodedata
import uuid

from app.rag.chunk_id import NAMESPACE_LEXGUARD, ma_dieu, ma_van_ban, phan_loai_thay_doi


def test_cung_dieu_luon_cung_ma():
    assert ma_dieu("45/2019/QH14", "Điều 25") == ma_dieu("45/2019/QH14", "Điều 25")


def test_ma_co_dinh_qua_cac_lan_chay_va_cac_may():
    """Mã phải giống hệt giá trị đã chốt — nếu đỏ là ai đó đổi NAMESPACE hoặc cách chuẩn hoá → mọi chunk_id đổi."""
    assert NAMESPACE_LEXGUARD == uuid.UUID("6f1c2a9e-4b7d-4e3a-9c55-1a2b3c4d5e6f")
    assert ma_dieu("45/2019/QH14", "Điều 25") == uuid.uuid5(NAMESPACE_LEXGUARD, "45/2019/QH14|Điều 25")


def test_khac_dieu_hoac_khac_luat_thi_khac_ma():
    assert ma_dieu("45/2019/QH14", "Điều 25") != ma_dieu("45/2019/QH14", "Điều 24")
    # "Điều 25" có ở cả 2 bộ luật → phải khác mã (lỗi L8)
    assert ma_dieu("45/2019/QH14", "Điều 25") != ma_dieu("91/2015/QH13", "Điều 25")
    assert ma_van_ban("45/2019/QH14") != ma_van_ban("91/2015/QH13")


def test_khoang_trang_va_dang_unicode_khong_lam_doi_ma():
    nfd = unicodedata.normalize("NFD", "Điều 25")
    assert ma_dieu("45/2019/QH14", nfd) == ma_dieu("45/2019/QH14", "Điều 25")
    assert ma_dieu(" 45/2019/QH14 ", "Điều  25") == ma_dieu("45/2019/QH14", "Điều 25")


def test_phan_loai_thay_doi():
    hien_co = {"a": ("x",), "b": ("y",), "c": ("z",)}
    moi = {"a": ("x",), "b": ("y-da-sua",), "d": ("moi",)}
    them, cap_nhat, khong_doi, xoa = phan_loai_thay_doi(hien_co, moi)
    assert (them, cap_nhat, khong_doi, xoa) == (["d"], ["b"], ["a"], ["c"])


def test_nap_lai_y_nguyen_thi_khong_co_gi_doi():
    du_lieu = {"a": ("x",), "b": ("y",)}
    assert phan_loai_thay_doi(du_lieu, dict(du_lieu)) == ([], [], ["a", "b"], [])
