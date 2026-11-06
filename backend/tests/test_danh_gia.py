"""Kiểm thử hàm chấm điểm của bộ đánh giá (task V7) — không cần model/DB."""
import json
from pathlib import Path

from app.rag.danh_gia import chon_nguong, chuan_hoa_nhan, hang_trung

_LABELS = Path(__file__).resolve().parents[2] / "data" / "evaluation" / "labels"


def test_doc_duoc_ca_dinh_dang_cu_va_moi():
    cu = chuan_hoa_nhan({"query": "q", "expected_article": "Điều 25"})
    assert cu["contract_type"] == "labor" and cu["expected"] == {("labor", "Điều 25")}
    moi = chuan_hoa_nhan({"query": "q", "contract_type": "lease",
                          "expected": [{"law_type": "civil", "article_number": "Điều 474"}]})
    assert moi["expected"] == {("civil", "Điều 474")}
    assert chuan_hoa_nhan({"query": "q", "contract_type": "lease", "expected": []})["expected"] == set()


def test_hang_trung_so_ca_luat_lan_so_dieu():
    kq = [("labor", "Điều 25"), ("civil", "Điều 474")]
    assert hang_trung(kq, {("civil", "Điều 474")}) == 2
    assert hang_trung(kq, {("civil", "Điều 25")}) is None  # cùng số Điều nhưng khác luật → không tính (L8)


def test_chon_nguong_tach_duoc_hai_nhom():
    ng = chon_nguong([0.7, 0.8, 0.6], [0.3, 0.4])
    assert 0.4 < ng["nguong"] <= 0.6 and ng["ti_le_dung"] == 1.0


def test_chon_nguong_hoa_thi_uu_tien_khong_bo_sot():
    ng = chon_nguong([0.5], [0.5])
    assert ng["nguong"] <= 0.5 and ng["giu_trong_kho"] == 1


def test_file_nhan_mau_dung_dinh_dang():
    du_lieu = json.loads((_LABELS / "rag_queries_mau_bo_sung.json").read_text(encoding="utf-8"))
    for it in du_lieu["items"]:
        n = chuan_hoa_nhan(it)
        assert n["contract_type"] in ("labor", "lease") and n["query"]
