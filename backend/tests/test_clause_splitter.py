"""Test cho app/services/clause_splitter.py (task G5). Không cần Docker/LLM thật.

3 hợp đồng mẫu trong tests/fixtures/ là văn bản TỰ SOẠN, không phải hợp đồng thật của ai.
"""
import json
from pathlib import Path

import pytest

from app.services import llm_service
from app.services.clause_splitter import NGUONG_VAN_BAN_DAI, tach_dieu_khoan

_FIXTURES = Path(__file__).parent / "fixtures"


def _doc(ten: str) -> str:
    return (_FIXTURES / ten).read_text(encoding="utf-8")


def test_tach_hop_dong_lao_dong_bang_regex():
    kq = tach_dieu_khoan(_doc("hop_dong_lao_dong.txt"))
    assert [d.clause_no for d in kq] == [1, 2, 3, 4]
    assert kq[0].content.startswith("Điều 1. Công việc")
    assert "thử việc 90 ngày" in kq[2].content


def test_bo_phan_mo_dau_va_chu_ky():
    kq = tach_dieu_khoan(_doc("hop_dong_lao_dong.txt"))
    assert "Căn cứ Bộ luật Lao động 2019" not in kq[0].content
    assert "Trần Thị Mẫu" not in kq[0].content
    assert "ĐẠI DIỆN BÊN A" not in kq[-1].content


def test_tach_hop_dong_thue_nha_bang_regex():
    kq = tach_dieu_khoan(_doc("hop_dong_thue_nha.txt"))
    assert [d.clause_no for d in kq] == [1, 2, 3, 4]
    assert kq[0].content.startswith("Điều 1. Đối tượng")
    assert "8.000.000 đồng/tháng" in kq[1].content
    assert "BÊN CHO THUÊ" not in kq[-1].content


def test_regex_thanh_cong_thi_khong_goi_llm(monkeypatch):
    def _no_goi(*_a, **_kw):
        raise AssertionError("không được gọi LLM khi regex đã tách được")

    monkeypatch.setattr(llm_service, "_goi_http", _no_goi)
    assert len(tach_dieu_khoan(_doc("hop_dong_lao_dong.txt"))) == 4


# ---------- nhánh LLM dự phòng (hợp đồng đánh số "1., 2." — không có chữ "Điều") ----------


@pytest.fixture
def van_ban_danh_so() -> str:
    text = _doc("hop_dong_danh_so.txt")
    assert len(text) > NGUONG_VAN_BAN_DAI and "Điều" not in text  # đúng ca cần LLM
    return text


def _llm_tra(clauses: list[dict]):
    def _fake(_system: str, _user: str) -> str:
        return json.dumps({"clauses": clauses}, ensure_ascii=False)

    return _fake


def test_khong_co_chu_dieu_thi_goi_llm(monkeypatch, van_ban_danh_so):
    monkeypatch.setattr(
        llm_service,
        "_goi_http",
        _llm_tra([{"clause_no": 1, "content": "1. Phạm vi công việc"}, {"clause_no": 2, "content": "2. Thời hạn"}]),
    )
    kq = tach_dieu_khoan(van_ban_danh_so)
    assert [d.clause_no for d in kq] == [1, 2]
    assert kq[0].content == "1. Phạm vi công việc"


def test_llm_boc_markdown_van_doc_duoc(monkeypatch, van_ban_danh_so):
    monkeypatch.setattr(
        llm_service,
        "_goi_http",
        lambda _s, _u: '```json\n{"clauses": [{"clause_no": 1, "content": "1. A"}]}\n```',
    )
    assert len(tach_dieu_khoan(van_ban_danh_so)) == 1


def test_llm_loi_thi_tra_ve_ket_qua_regex(monkeypatch, van_ban_danh_so):
    def _no(*_a, **_kw):
        raise llm_service.LLMUnavailableError("hết quota")

    monkeypatch.setattr(llm_service, "_goi_http", _no)
    assert tach_dieu_khoan(van_ban_danh_so) == []


def test_llm_tra_sai_khuon_thi_tra_ve_ket_qua_regex(monkeypatch, van_ban_danh_so):
    monkeypatch.setattr(llm_service, "_goi_http", lambda _s, _u: '{"clauses": [{"content": ""}]}')
    assert tach_dieu_khoan(van_ban_danh_so) == []


# ---------- ca biên ----------


def test_van_ban_rong_tra_ve_danh_sach_rong():
    assert tach_dieu_khoan("") == []
    assert tach_dieu_khoan("   \n\n  ") == []
    assert tach_dieu_khoan(None) == []


def test_dan_chieu_luat_khong_bi_coi_la_tieu_de():
    text = (
        "Điều 1. Nghĩa vụ của người sử dụng lao động\n"
        "Theo Điều 25 của Bộ luật Lao động 2019, mức lương thử việc không thấp hơn 85%.\n"
        "Điều 2. Quyền của người lao động\n"
        "Người lao động được hưởng các quyền theo quy định."
    )
    kq = tach_dieu_khoan(text)
    assert [d.clause_no for d in kq] == [1, 2]
    assert "Điều 25 của Bộ luật Lao động 2019" in kq[0].content


def test_van_ban_ngan_khong_co_dieu_thi_khong_goi_llm(monkeypatch):
    monkeypatch.setattr(llm_service, "_goi_http", lambda *_a: (_ for _ in ()).throw(AssertionError("không gọi LLM")))
    assert tach_dieu_khoan("Chỉ một câu ngắn, không có cấu trúc điều khoản.") == []


def test_mot_dieu_duy_nhat_van_tra_ve():
    kq = tach_dieu_khoan("Điều 1. Nội dung duy nhất\nChi tiết của điều khoản.")
    assert len(kq) == 1 and kq[0].clause_no == 1
