"""Test máy trạng thái của phiên phân tích (API Contract 4.1) — repo giả, không cần DB."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.errors import AppError
from app.services.analysis_service import AnalysisService
from app.services.extraction_service import GIOI_HAN_BYTE, Extraction


class RepoGia:
    """Chỉ hiện thực đúng những hàm start_analysis cần gọi."""

    def __init__(self, session):
        self.session = session
        self.da_mark_analyzing = False
        self.da_xoa_ket_qua = False
        self.het_han = False

    def get_session_for_user(self, session_id, user_id):
        if self.session is None or self.session.id != session_id:
            return None
        return self.session

    def session_is_expired(self, session):
        return self.het_han

    def delete_analysis_result(self, session_id):
        self.da_xoa_ket_qua = True

    def mark_analyzing(self, session_id):
        self.da_mark_analyzing = True
        self.session.status = "analyzing"


def _phien(status: str, user_id=None):
    return SimpleNamespace(id=uuid4(), user_id=user_id or uuid4(), status=status)


@pytest.mark.parametrize("expired", [False, True])
def test_history_recent_completed(expired):
    from app.services.chat_service import ChatService

    session = _phien("completed")
    session.created_at = datetime.now(timezone.utc) - timedelta(days=2)
    session.expires_at = session.created_at + timedelta(days=1 if expired else 3)
    session.contract_type = "labor"
    session.working_text = "Bản thảo"
    session.analysis_started_at = session.completed_at = None
    clause = SimpleNamespace(id=uuid4(), clause_no=1, content="Điều khoản đã phân tích",
                             assessment_status="ASSESSED", risk_level="HIGH", is_violation=True,
                             reason="Rủi ro", confidence=.95)
    repo = RepoGia(session)
    repo.het_han = expired
    repo.list_clauses = lambda _: [clause]
    repo.list_citations_for_clauses = lambda _: []
    service = AnalysisService(repo)
    args = dict(session_id=session.id, user_id=session.user_id)
    detail = service.get_contract_session(**args)
    assert detail.status == "completed"
    assert detail.text == ("" if expired else session.working_text)
    result = service.get_analysis_result(**args)
    assert result.clauses[0].content == clause.content
    assert result.summary.high == 1
    if expired:
        with pytest.raises(AppError) as error:
            ChatService(repo).get_messages(**args, clause_id=clause.id, page=1, page_size=10)
        assert (error.value.status_code, error.value.code) == (410, "SESSION_EXPIRED")
        with pytest.raises(AppError) as error:
            service.update_contract_text(**args, text="Sửa")
        assert error.value.status_code == 410


@pytest.mark.parametrize("status", ["extracted", "failed", "analyzing"])
def test_expired_without_completed_analysis(status):
    session = _phien(status)
    repo = RepoGia(session)
    repo.het_han = True
    service = AnalysisService(repo)
    for read in (service.get_contract_session, service.get_analysis_result):
        with pytest.raises(AppError) as error:
            read(session_id=session.id, user_id=session.user_id)
        assert error.value.status_code == 410


def test_phien_extracted_bat_dau_duoc():
    phien = _phien("extracted")
    repo = RepoGia(phien)

    ket_qua = AnalysisService(repo).start_analysis(session_id=phien.id, user_id=phien.user_id)

    assert ket_qua.status == "analyzing"
    assert repo.da_mark_analyzing is True
    assert repo.da_xoa_ket_qua is False


def test_phien_failed_thi_xoa_ket_qua_do_roi_chay_lai():
    phien = _phien("failed")
    repo = RepoGia(phien)

    AnalysisService(repo).start_analysis(session_id=phien.id, user_id=phien.user_id)

    assert repo.da_xoa_ket_qua is True
    assert repo.da_mark_analyzing is True


@pytest.mark.parametrize("trang_thai", ["analyzing", "completed"])
def test_trang_thai_khac_tra_409(trang_thai):
    phien = _phien(trang_thai)
    repo = RepoGia(phien)

    with pytest.raises(AppError) as loi:
        AnalysisService(repo).start_analysis(session_id=phien.id, user_id=phien.user_id)

    assert loi.value.status_code == 409
    assert loi.value.code == "INVALID_STATE"
    assert repo.da_mark_analyzing is False


def test_khong_tim_thay_phien_tra_404():
    repo = RepoGia(None)

    with pytest.raises(AppError) as loi:
        AnalysisService(repo).start_analysis(session_id=uuid4(), user_id=uuid4())

    assert loi.value.status_code == 404


def test_phien_het_han_tra_410():
    phien = _phien("extracted")
    repo = RepoGia(phien)
    repo.het_han = True

    with pytest.raises(AppError) as loi:
        AnalysisService(repo).start_analysis(session_id=phien.id, user_id=phien.user_id)

    assert loi.value.status_code == 410


def test_upload_returns_review_flags_alongside_usable_text(monkeypatch):
    session = _phien("extracted")
    session.expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    repo = SimpleNamespace(create_session=lambda **_: session)
    monkeypatch.setattr(
        "app.services.analysis_service.extract_contract",
        lambda *_, **__: Extraction("Văn bản", "ocr", ["Ảnh có vùng nghi lóa."], ["Dòng 1 · CCCD"]),
    )

    result = AnalysisService(repo).upload_contract(
        user_id=session.user_id, contract_type="labor", filename="photo.jpg", data=b"photo",
    )

    assert result.ocr_review.needs_review and result.ocr_review.retake_suggested
    assert result.ocr_confidence is None and result.text == "Văn bản"


def test_upload_empty_image_suggests_retaking_without_creating_session(monkeypatch):
    def unexpected(**_):
        pytest.fail("An unreadable image must not create a session.")

    monkeypatch.setattr(
        "app.services.analysis_service.extract_contract",
        lambda *_, **__: Extraction("", "ocr", ["Ảnh quá tối."]),
    )
    with pytest.raises(AppError) as error:
        AnalysisService(SimpleNamespace(create_session=unexpected)).upload_contract(
            user_id=uuid4(), contract_type="labor", filename="photo.jpg", data=b"photo",
        )

    assert error.value.status_code == 422
    assert error.value.details["ocr_review"]["retake_suggested"] is True


@pytest.mark.parametrize("filename", ["camera.jpg", "contract-scan.pdf"])
def test_only_file_upload_has_ten_megabyte_limit(monkeypatch, filename):
    session = _phien("extracted")
    session.expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    service = AnalysisService(SimpleNamespace(create_session=lambda **_: session))
    data = b"x" * (GIOI_HAN_BYTE + 4096)

    def extract(received, name, *, photo_scan):
        assert received == data and name == filename and photo_scan
        return Extraction("Nội dung OCR", "ocr")

    monkeypatch.setattr("app.services.analysis_service.extract_contract", extract)
    with pytest.raises(AppError) as error:
        service.upload_contract(
            user_id=session.user_id, contract_type="labor", filename=filename, data=data,
        )
    assert error.value.status_code == 413

    result = service.upload_contract(
        user_id=session.user_id, contract_type="labor", filename=filename, data=data,
        photo_scan=True,
    )
    assert result.extraction_method == "ocr"
