"""Test máy trạng thái của phiên phân tích (API Contract 4.1) — repo giả, không cần DB."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.errors import AppError
from app.services.analysis_service import AnalysisService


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
