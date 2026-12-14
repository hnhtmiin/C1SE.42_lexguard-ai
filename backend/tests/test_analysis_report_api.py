
"""Kiểm thử API xuất báo cáo PDF phân tích hợp đồng."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import analysis as analysis_api
from app.core.database import get_db
from app.core.security import get_current_user_id
from app.main import app


USER_ID = uuid4()


class RepoGia:
    """Repository giả để kiểm thử AnalysisService mà không cần database."""

    def __init__(self, session=None, *, expired=False, clauses=None):
        self.session = session
        self.expired = expired
        self.clauses = clauses or []

    def get_session_for_user(self, session_id, user_id):
        if (
            self.session is None
            or self.session.id != session_id
            or self.session.user_id != user_id
        ):
            return None
        return self.session

    def session_is_expired(self, session):
        return self.expired

    def list_clauses(self, session_id):
        return self.clauses

    def list_citations_for_clauses(self, clause_ids):
        return []


def _tao_phien(status="completed", user_id=USER_ID):
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        status=status,
        contract_type="labor",
        analysis_started_at=now - timedelta(seconds=10),
        completed_at=now,
    )


def _tao_clause():
    return SimpleNamespace(
        id=uuid4(),
        clause_no=1,
        content="Người lao động phải làm thêm giờ không giới hạn.",
        assessment_status="ASSESSED",
        risk_level="HIGH",
        is_violation=True,
        reason="Điều khoản có dấu hiệu vi phạm quy định pháp luật.",
        confidence=0.95,
    )


@pytest.fixture
def client():
    """TestClient với database và xác thực được thay thế."""

    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = lambda: object()
    app.dependency_overrides[get_current_user_id] = lambda: USER_ID

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


def _mock_repository(monkeypatch, repo):
    monkeypatch.setattr(
        analysis_api,
        "AnalysisRepository",
        lambda db: repo,
    )


def test_export_report_pdf_success(client, monkeypatch):
    """Phiên completed, đúng chủ sở hữu: trả về file PDF."""

    session = _tao_phien()
    repo = RepoGia(session, clauses=[_tao_clause()])
    _mock_repository(monkeypatch, repo)

    pdf_bytes = b"%PDF-1.4\nLexGuard AI test PDF"

    def fake_generate(result):
        assert result.session_id == session.id
        assert result.status == "completed"
        assert result.summary.total_clauses == 1
        return pdf_bytes

    monkeypatch.setattr(
        analysis_api,
        "generate_analysis_report_pdf",
        fake_generate,
    )

    response = client.get(
        f"/api/analysis/{session.id}/report.pdf"
    )

    assert response.status_code == 200
    assert response.content == pdf_bytes
    assert response.headers["content-type"] == "application/pdf"
    assert (
        response.headers["content-disposition"]
        == f'attachment; filename="lexguard-analysis-{session.id}.pdf"'
    )
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_export_report_pdf_session_not_found(client, monkeypatch):
    """Không tìm thấy phiên hoặc người dùng không sở hữu phiên: 404."""

    session = _tao_phien(user_id=uuid4())
    repo = RepoGia(session)
    _mock_repository(monkeypatch, repo)

    response = client.get(
        f"/api/analysis/{session.id}/report.pdf"
    )

    assert response.status_code == 404


def test_export_report_pdf_session_expired(client, monkeypatch):
    """Phiên đã hết hạn: 410."""

    session = _tao_phien()
    repo = RepoGia(session, expired=True)
    _mock_repository(monkeypatch, repo)

    response = client.get(
        f"/api/analysis/{session.id}/report.pdf"
    )

    assert response.status_code == 410


@pytest.mark.parametrize("status", ["analyzing", "failed"])
def test_export_report_pdf_rejects_incomplete_session(
    client,
    monkeypatch,
    status,
):
    """Không xuất PDF khi phiên chưa hoàn tất hoặc phân tích thất bại."""

    session = _tao_phien(status=status)
    repo = RepoGia(session, clauses=[_tao_clause()])
    _mock_repository(monkeypatch, repo)

    def unexpected_generate(result):
        pytest.fail("Không được gọi hàm tạo PDF khi session chưa completed.")

    monkeypatch.setattr(
        analysis_api,
        "generate_analysis_report_pdf",
        unexpected_generate,
    )

    response = client.get(
        f"/api/analysis/{session.id}/report.pdf"
    )

    assert response.status_code == 409


def test_export_report_pdf_font_not_configured(client, monkeypatch):
    """Không cấu hình được font tiếng Việt: trả về HTTP 503."""

    session = _tao_phien()
    repo = RepoGia(session, clauses=[_tao_clause()])
    _mock_repository(monkeypatch, repo)

    def fake_generate(result):
        raise analysis_api.PDFFontNotFoundError("PDF font not configured")

    monkeypatch.setattr(
        analysis_api,
        "generate_analysis_report_pdf",
        fake_generate,
    )

    response = client.get(
        f"/api/analysis/{session.id}/report.pdf"
    )

    assert response.status_code == 503

    response_text = response.text
    assert (
        "Dịch vụ xuất PDF hiện chưa được cấu hình font hỗ trợ tiếng Việt."
        in response_text
    )
