"""Unit test cho data/scripts/danh_gia_dau_cuoi.py (task G7) — không cần Docker/LLM.

Chỉ test phần hàm thuần (đọc nhãn, tra loại luật, chấm điểm, phân loại lỗi).
Đường chạy thật (tach_dieu_khoan + phan_tich_dieu_khoan + LLM) nằm trong main().
"""

import importlib.util
import json
from pathlib import Path

import pytest

from app.schemas.llm import KetQuaDieuKhoan, TrichDanDaKiemChung

_SCRIPT = Path(__file__).resolve().parents[2] / "data" / "scripts" / "danh_gia_dau_cuoi.py"
_spec = importlib.util.spec_from_file_location("danh_gia_dau_cuoi", _SCRIPT)
g7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g7)

_GOC = Path(__file__).resolve().parents[2]
_MAP_LOAI = {"Bộ luật Lao động 2019": "labor", "Bộ luật Dân sự 2015": "civil"}


def _nhan(expected=(), co_vi_pham=False, expected_risk="LOW", clause_no=1):
    return {
        "clause_no": clause_no,
        "expected": [{"law_type": lt, "article_number": a} for lt, a in expected],
        "co_vi_pham": co_vi_pham,
        "expected_risk": expected_risk,
    }


def _kq(risk="LOW", vi_pham=False, cites=(), status="ASSESSED"):
    if status == "INSUFFICIENT_EVIDENCE":
        return KetQuaDieuKhoan(content="điều khoản", assessment_status="INSUFFICIENT_EVIDENCE")
    return KetQuaDieuKhoan(
        content="điều khoản",
        assessment_status="ASSESSED",
        risk_level=risk,
        is_violation=vi_pham,
        confidence=0.9,
        citations=[
            TrichDanDaKiemChung(legal_chunk_id=f"c{i}", law="Bộ luật Lao động 2019", article=a, quote="…")
            for i, a in enumerate(cites)
        ],
    )


def test_doc_nhan_bo_qua_file_khong_phai_per_contract(tmp_path):
    (tmp_path / "lao_dong_01.json").write_text(
        json.dumps({"contract_id": "lao_dong_01", "contract_type": "labor", "clauses": []}),
        encoding="utf-8",
    )
    (tmp_path / "rag_queries.json").write_text(json.dumps({"items": [{"query": "x"}]}), encoding="utf-8")
    assert [d["contract_id"] for _, d in g7.doc_nhan(sorted(tmp_path.glob("*.json")))] == ["lao_dong_01"]


def test_anh_xa_loai_luat_doc_tu_file_luat_that():
    anh_xa = g7.anh_xa_loai_luat(_GOC)
    assert anh_xa["Bộ luật Lao động 2019"] == "labor"
    assert anh_xa["Bộ luật Dân sự 2015"] == "civil"


def test_trich_dung_thi_khong_phai_loi():
    nhan = _nhan(expected=[("labor", "Điều 25")])
    kq = _kq(cites=["Điều 25"])
    assert g7.phan_loai_loi(nhan, kq, {("labor", "Điều 25")}, _MAP_LOAI) is None


def test_dieu_dung_khong_co_trong_ngu_canh_la_loi_truy_xuat():
    nhan = _nhan(expected=[("labor", "Điều 25")])
    kq = _kq(cites=["Điều 24"])
    assert g7.phan_loai_loi(nhan, kq, {("labor", "Điều 24")}, _MAP_LOAI) == "truy_xuat"


def test_co_trong_ngu_canh_nhung_trich_sai_la_loi_llm():
    nhan = _nhan(expected=[("labor", "Điều 25")])
    kq = _kq(cites=["Điều 24"])
    assert g7.phan_loai_loi(nhan, kq, {("labor", "Điều 24"), ("labor", "Điều 25")}, _MAP_LOAI) == "llm"


def test_sai_muc_rui_ro_cung_la_loi_llm():
    nhan = _nhan(expected=[("labor", "Điều 25")], expected_risk="HIGH")
    kq = _kq(risk="LOW", cites=["Điều 25"])
    assert g7.phan_loai_loi(nhan, kq, {("labor", "Điều 25")}, _MAP_LOAI) == "llm"


def test_nhan_khong_co_can_cu_thi_insufficient_la_dung():
    nhan = _nhan(expected=[], co_vi_pham=True, expected_risk="HIGH")
    assert g7.phan_loai_loi(nhan, _kq(status="INSUFFICIENT_EVIDENCE"), set(), _MAP_LOAI) is None


def test_nhan_khong_co_can_cu_ma_llm_ket_luan_la_loi_llm():
    nhan = _nhan(expected=[], co_vi_pham=True, expected_risk="HIGH")
    assert g7.phan_loai_loi(nhan, _kq(vi_pham=True, cites=["Điều 25"]), set(), _MAP_LOAI) == "llm"


def test_canh_bao_sai_va_bo_sot():
    kq = _kq(vi_pham=True, cites=["Điều 25"])
    assert g7.cham_mot_dieu(_nhan(expected=[("labor", "Điều 25")], co_vi_pham=False), kq, set(), _MAP_LOAI)[
        "canh_bao_sai"
    ]
    kq2 = _kq(vi_pham=False, cites=["Điều 25"])
    assert g7.cham_mot_dieu(_nhan(expected=[("labor", "Điều 25")], co_vi_pham=True), kq2, set(), _MAP_LOAI)["bo_sot"]


def test_tong_hop_tinh_dung_ti_le():
    ds = [
        g7.cham_mot_dieu(_nhan(expected=[("labor", "Điều 25")]), _kq(cites=["Điều 25"]), {("labor", "Điều 25")}, _MAP_LOAI),
        g7.cham_mot_dieu(_nhan(expected=[("labor", "Điều 26")], clause_no=2), _kq(cites=["Điều 24"]), set(), _MAP_LOAI),
    ]
    tong = g7.tong_hop(ds)
    assert tong["so_dieu"] == 2
    assert tong["recall"] == 50.0
    assert tong["loi_truy_xuat"] == 1
    assert tong["loi_llm"] == 0


class _Loi429(Exception):
    code = "RATE_LIMITED"


def test_goi_kem_thu_lai_thu_lai_khi_gap_429(monkeypatch):
    monkeypatch.setattr(g7.time, "sleep", lambda _giay: None)
    dem = {"lan": 0}

    def ham():
        dem["lan"] += 1
        if dem["lan"] < 3:
            raise _Loi429()
        return "ok"

    assert g7._goi_kem_thu_lai(ham, 0.1) == "ok"
    assert dem["lan"] == 3


def test_goi_kem_thu_lai_khong_che_loi_khac():
    def ham():
        raise ValueError("lỗi thật")

    with pytest.raises(ValueError):
        g7._goi_kem_thu_lai(ham, 0.1)
