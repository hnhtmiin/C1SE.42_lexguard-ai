"""Kiểm thử prompts.py + llm_service.py (task V4) bằng LLM GIẢ — không cần khoá LLM, không tốn tiền."""
import io
import json
import urllib.error

import pytest

from app.rag.prompts import SYSTEM_PHAN_TICH, tao_prompt_phan_tich
from app.rag.types import LegalContextItem
from app.services import llm_service as ls
from app.services.llm_service import LLMUnavailableError

_CONTEXT = [
    LegalContextItem(source_id="id-25", law="Bộ luật Lao động 2019", law_type="labor", article="Điều 25",
                     title="Thời gian thử việc", content="Không quá 60 ngày ...", retrieval_method="vector", score=0.71),
    LegalContextItem(source_id="id-24", law="Bộ luật Lao động 2019", law_type="labor", article="Điều 24",
                     title="Thử việc", content="...", retrieval_method="graph", score=0.71,
                     via_relation="REFERENCES", expanded_from="id-25"),
]
_DUNG = json.dumps({
    "assessment_status": "ASSESSED", "risk_level": "HIGH", "is_violation": True,
    "reason": "Thử việc 90 ngày vượt 60 ngày.", "confidence": 0.9, "citations": [{"source_id": "id-25"}],
})


# ---------- prompts ----------


def test_prompt_co_dieu_khoan_va_source_id_nhung_khong_lo_truong_noi_bo():
    p = tao_prompt_phan_tich("Thời gian thử việc 90 ngày.", _CONTEXT)
    assert "Thời gian thử việc 90 ngày." in p and "id-25" in p and "Bộ luật Lao động 2019" in p
    # retrieval_method / via_relation / score không đưa cho LLM (GRAPHRAG_SPEC 5.4)
    assert "retrieval_method" not in p and "REFERENCES" not in p and "0.71" not in p
    assert "INSUFFICIENT_EVIDENCE" in SYSTEM_PHAN_TICH and "source_id" in SYSTEM_PHAN_TICH


# ---------- danh_gia_dieu_khoan với LLM giả ----------


@pytest.fixture
def llm_gia(monkeypatch):
    """LLM giả trả lần lượt các câu trong danh sách `tra_loi`; đếm số lần gọi."""
    st = {"tra_loi": [], "so_lan": 0, "user": []}

    def goi(system, user):
        st["so_lan"] += 1
        st["user"].append(user)
        tl = st["tra_loi"].pop(0)
        if isinstance(tl, Exception):
            raise tl
        return tl

    monkeypatch.setattr(ls, "_goi_http", goi)
    return st


def test_dung_khuon_ngay_lan_dau(llm_gia):
    llm_gia["tra_loi"] = [_DUNG]
    kq = ls.danh_gia_dieu_khoan("x", _CONTEXT)
    assert kq.risk_level == "HIGH" and kq.citations[0].source_id == "id-25" and llm_gia["so_lan"] == 1


def test_boc_duoc_json_bi_bao_markdown(llm_gia):
    llm_gia["tra_loi"] = ["```json\n" + _DUNG + "\n```"]
    assert ls.danh_gia_dieu_khoan("x", _CONTEXT).assessment_status == "ASSESSED"


def test_sai_khuon_lan_1_dung_lan_2_thi_thanh_cong_va_co_nhac_loi(llm_gia):
    llm_gia["tra_loi"] = ['{"assessment_status": "OK"}', _DUNG]
    assert ls.danh_gia_dieu_khoan("x", _CONTEXT).risk_level == "HIGH"
    assert llm_gia["so_lan"] == 2 and "KHÔNG hợp lệ" in llm_gia["user"][1]


def test_sai_khuon_2_lan_thi_bao_llm_unavailable(llm_gia):
    llm_gia["tra_loi"] = ["không phải JSON", '{"risk_level": "CRITICAL"}']
    with pytest.raises(LLMUnavailableError) as e:
        ls.danh_gia_dieu_khoan("x", _CONTEXT)
    assert e.value.code == "LLM_SERVICE_UNAVAILABLE"


def test_loi_ket_noi_duoc_chuyen_tiep_khong_thu_lai(llm_gia):
    llm_gia["tra_loi"] = [LLMUnavailableError("timeout")]
    with pytest.raises(LLMUnavailableError):
        ls.danh_gia_dieu_khoan("x", _CONTEXT)
    assert llm_gia["so_lan"] == 1


# ---------- _goi_http: cấu hình, mã lỗi HTTP, đọc phản hồi từng nhà cung cấp ----------


@pytest.fixture
def cau_hinh(monkeypatch):
    def dat(provider="anthropic", key="sk-test", model="model-test"):
        monkeypatch.setattr(ls.settings, "LLM_PROVIDER", provider)
        monkeypatch.setattr(ls.settings, "LLM_API_KEY", key)
        monkeypatch.setattr(ls.settings, "LLM_MODEL", model)
        monkeypatch.setattr(ls.settings, "LLM_BASE_URL", "")
    return dat


class _PhanHoi(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture(autouse=True)
def _khong_ng_that(monkeypatch):
    """llm_service thử lại có time.sleep — để thật thì cả file mất ~30s. Test không cần chờ."""
    monkeypatch.setattr(ls.time, "sleep", lambda *_a: None)


def test_chua_co_khoa_thi_bao_loi_cau_hinh_khong_goi_mang(cau_hinh, monkeypatch):
    cau_hinh(key="")
    monkeypatch.setattr(ls.urllib.request, "urlopen", lambda *a, **k: pytest.fail("không được gọi mạng"))
    with pytest.raises(LLMUnavailableError) as e:
        ls._goi_http("s", "u")
    assert e.value.code == "VALIDATION_ERROR"


@pytest.mark.parametrize("status,code", [(429, "RATE_LIMITED"), (401, "UNAUTHENTICATED"), (503, "LLM_SERVICE_UNAVAILABLE")])
def test_ma_loi_http(cau_hinh, monkeypatch, status, code):
    cau_hinh()

    def loi(*a, **k):
        raise urllib.error.HTTPError("u", status, "x", {}, None)

    monkeypatch.setattr(ls.urllib.request, "urlopen", loi)
    with pytest.raises(LLMUnavailableError) as e:
        ls._goi_http("s", "u")
    assert e.value.code == code


def test_503_duoc_thu_lai_va_thanh_cong(cau_hinh, monkeypatch):
    """Nhà cung cấp free-tier thỉnh thoảng trả 503 'service_busy' vài giây — phải tự thử lại,
    không được để chết cả phiên phân tích (lỗi thật gặp khi chạy data/scripts/danh_gia_dau_cuoi.py)."""
    cau_hinh("openai-compatible")
    so_lan_goi = []

    def mo(req, timeout):
        so_lan_goi.append(1)
        if len(so_lan_goi) < 3:
            raise urllib.error.HTTPError("u", 503, "x", {}, None)
        return _PhanHoi(json.dumps({"choices": [{"message": {"content": _DUNG}}]}).encode())

    monkeypatch.setattr(ls.urllib.request, "urlopen", mo)
    assert ls._goi_http("s", "u") == _DUNG
    assert len(so_lan_goi) == 3


def test_401_khong_bi_thu_lai(cau_hinh, monkeypatch):
    """Sai key thì thử lại chỉ mất giờ: gọi đúng 1 lần rồi báo lỗi."""
    cau_hinh("openai-compatible")
    so_lan_goi = []

    def mo(req, timeout):
        so_lan_goi.append(1)
        raise urllib.error.HTTPError("u", 401, "x", {}, None)

    monkeypatch.setattr(ls.urllib.request, "urlopen", mo)
    with pytest.raises(LLMUnavailableError) as e:
        ls._goi_http("s", "u")
    assert e.value.code == "UNAUTHENTICATED"
    assert len(so_lan_goi) == 1


def test_mat_mang_thi_llm_unavailable(cau_hinh, monkeypatch):
    cau_hinh()

    def loi(*a, **k):
        raise urllib.error.URLError("mất mạng")

    monkeypatch.setattr(ls.urllib.request, "urlopen", loi)
    with pytest.raises(LLMUnavailableError):
        ls._goi_http("s", "u")


def test_doc_phan_hoi_anthropic_va_gui_system_rieng(cau_hinh, monkeypatch):
    cau_hinh("anthropic")
    gui = {}

    def mo(req, timeout):
        gui["body"] = json.loads(req.data)
        return _PhanHoi(json.dumps({"content": [{"type": "text", "text": _DUNG}]}).encode())

    monkeypatch.setattr(ls.urllib.request, "urlopen", mo)
    assert ls._goi_http("HE_THONG", "NGUOI_DUNG") == _DUNG
    assert gui["body"]["system"] == "HE_THONG" and gui["body"]["messages"][0]["content"] == "NGUOI_DUNG"


def test_doc_phan_hoi_openai(cau_hinh, monkeypatch):
    cau_hinh("openai-compatible")
    monkeypatch.setattr(
        ls.urllib.request, "urlopen",
        lambda req, timeout: _PhanHoi(json.dumps({"choices": [{"message": {"content": _DUNG}}]}).encode()),
    )
    assert ls._goi_http("s", "u") == _DUNG


# ---------- Lỗi tìm thấy khi review lại (31/10) ----------


@pytest.mark.parametrize("mo", [
    lambda req, timeout: _PhanHoi(b"<html>Bad gateway</html>"),               # HTTP 200 nhưng không phải JSON
    lambda req, timeout: (_ for _ in ()).throw(ConnectionResetError("reset")),  # mất kết nối giữa chừng
    lambda req, timeout: (_ for _ in ()).throw(TimeoutError("timed out")),      # hết hạn chờ
])
def test_moi_loi_mang_hoac_phan_hoi_hong_deu_thanh_llm_unavailable(cau_hinh, monkeypatch, mo):
    """Trước: JSONDecodeError / ConnectionResetError lọt ra ngoài → backend không bắt được."""
    cau_hinh()
    monkeypatch.setattr(ls.urllib.request, "urlopen", mo)
    with pytest.raises(LLMUnavailableError):
        ls._goi_http("s", "u")


def test_doc_duoc_json_co_cau_dan_truoc_sau(llm_gia):
    llm_gia["tra_loi"] = ["Đây là kết quả phân tích:\n" + _DUNG + "\nHết."]
    assert ls.danh_gia_dieu_khoan("x", _CONTEXT).risk_level == "HIGH" and llm_gia["so_lan"] == 1
