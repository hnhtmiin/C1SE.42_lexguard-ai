
from uuid import uuid4

import pytest

from app.schemas.analysis import (
    AnalysisResultOut,
    CitationOut,
    ClauseOut,
    SummaryOut,
)
from app.services.report_service import generate_analysis_report_pdf


@pytest.fixture
def completed_analysis():
    """Tạo kết quả phân tích giả lập với đủ các mức rủi ro."""

    return AnalysisResultOut(
        session_id=uuid4(),
        contract_type="labor",
        status="completed",
        summary=SummaryOut(
            total_clauses=3,
            high=1,
            medium=1,
            low=0,
            insufficient=1,
        ),
        processing_time_ms=1500,
        clauses=[
            ClauseOut(
                clause_id=uuid4(),
                clause_no=1,
                content="Người lao động phải làm thêm giờ theo yêu cầu của công ty.",
                assessment_status="completed",
                risk_level="HIGH",
                is_violation=True,
                reason="Điều khoản chưa thể hiện đầy đủ điều kiện làm thêm giờ.",
                confidence=0.95,
                citations=[
                    CitationOut(
                        legal_chunk_id=uuid4(),
                        law="Bộ luật Lao động 2019",
                        article="Điều 107",
                        quote="Người sử dụng lao động chỉ được sử dụng người lao động làm thêm giờ khi đáp ứng các điều kiện theo quy định.",
                    )
                ],
            ),
            ClauseOut(
                clause_id=uuid4(),
                clause_no=2,
                content="Thời hạn hợp đồng là 12 tháng.",
                assessment_status="completed",
                risk_level="MEDIUM",
                is_violation=False,
                reason="Cần kiểm tra thêm các điều khoản liên quan.",
                confidence=0.80,
                citations=[],
            ),
            ClauseOut(
                clause_id=uuid4(),
                clause_no=3,
                content="Một số nội dung chưa rõ ràng.",
                assessment_status="INSUFFICIENT_EVIDENCE",
                risk_level=None,
                is_violation=None,
                reason="Chưa có đủ căn cứ pháp lý đã xác minh.",
                confidence=None,
                citations=[],
            ),
        ],
    )


def test_generate_analysis_report_pdf_success(completed_analysis):
    """PDF được tạo thành công từ kết quả phân tích hoàn chỉnh."""

    pdf_bytes = generate_analysis_report_pdf(completed_analysis)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 0
    assert pdf_bytes.startswith(b"%PDF-")
    assert b"%%EOF" in pdf_bytes


def test_generate_analysis_report_pdf_rejects_incomplete_analysis(
    completed_analysis,
):
    """Không tạo báo cáo nếu phiên phân tích chưa hoàn thành."""

    completed_analysis.status = "processing"

    with pytest.raises(ValueError, match="Only completed"):
        generate_analysis_report_pdf(completed_analysis)


def test_generate_analysis_report_pdf_rejects_empty_clauses(
    completed_analysis,
):
    """Không tạo báo cáo nếu không có điều khoản phân tích."""

    completed_analysis.clauses = []

    with pytest.raises(ValueError, match="without analysis clauses"):
        generate_analysis_report_pdf(completed_analysis)


def test_generate_analysis_report_pdf_accepts_missing_summary(
    completed_analysis,
):
    """Service tự tính summary nếu API không cung cấp summary."""

    completed_analysis.summary = None

    pdf_bytes = generate_analysis_report_pdf(completed_analysis)

    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 0
