"""LLM Output Schema — khuôn JSON bắt buộc mà mô hình phải trả về (Phụ lục A) — task C0.

Gồm 3 nhóm:
  1. LLMClauseOutput: đúng khuôn API_CONTRACT Phụ lục A.1 — dùng để validate câu trả lời thô của LLM.
  2. KetQuaDieuKhoan: kết quả CUỐI giao cho backend, đã qua kiểm chứng trích dẫn — khớp cột bảng
     analysis_clauses + danh sách clause_citations.
  3. DieuKhoan: một điều khoản sau khi tách hợp đồng (clause_splitter).

Không import app.models ở đây để schema không kéo theo kết nối database; các giá trị Literal được test
đối chiếu với enum trong app/models/analysis.py (tests/test_giao_dien.py).
"""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Khớp enum AssessmentStatus, RiskLevel trong app/models/analysis.py
AssessmentStatus = Literal["ASSESSED", "INSUFFICIENT_EVIDENCE"]
RiskLevel = Literal["HIGH", "MEDIUM", "LOW"]


def _kiem_rang_buoc_danh_gia(status: str, risk_level, is_violation, confidence, citations: list) -> None:
    """Ràng buộc Phụ lục A.1: INSUFFICIENT_EVIDENCE ⇒ risk/violation/confidence null, citations rỗng;
    ASSESSED ⇒ phải có đủ risk_level, is_violation, confidence."""
    if status == "INSUFFICIENT_EVIDENCE":
        if risk_level is not None or is_violation is not None or confidence is not None:
            raise ValueError("INSUFFICIENT_EVIDENCE thì risk_level, is_violation, confidence phải là null")
        if citations:
            raise ValueError("INSUFFICIENT_EVIDENCE thì citations phải rỗng")
    elif risk_level is None or is_violation is None or confidence is None:
        raise ValueError("ASSESSED thì phải có risk_level, is_violation và confidence")


# ---------- 1. Câu trả lời thô của LLM (Phụ lục A.1) ----------


class LLMCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str  # LLM chỉ được CHỌN trong legal_context đã gửi — kiểm chứng ở citation_service


class LLMClauseOutput(BaseModel):
    """Khuôn LLM bắt buộc trả về khi phân tích 1 điều khoản. Thừa trường / sai kiểu → ValidationError
    (llm_service sẽ thử lại 1 lần rồi báo lỗi)."""

    model_config = ConfigDict(extra="forbid")

    assessment_status: AssessmentStatus
    risk_level: RiskLevel | None = None
    is_violation: bool | None = None
    reason: str
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    citations: list[LLMCitation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _kiem_rang_buoc(self) -> "LLMClauseOutput":
        _kiem_rang_buoc_danh_gia(
            self.assessment_status, self.risk_level, self.is_violation, self.confidence, self.citations
        )
        return self


# ---------- 2. Kết quả cuối giao cho backend ----------


class TrichDanDaKiemChung(BaseModel):
    """Một dòng clause_citations — mọi trường do backend điền từ database, KHÔNG lấy chữ LLM viết."""

    model_config = ConfigDict(extra="forbid")

    legal_chunk_id: str
    law: str
    article: str
    quote: str


class KetQuaDieuKhoan(BaseModel):
    """Kết quả phân tích 1 điều khoản: khớp cột analysis_clauses + danh sách clause_citations."""

    model_config = ConfigDict(extra="forbid")

    clause_no: int | None = None
    content: str
    assessment_status: AssessmentStatus
    risk_level: RiskLevel | None = None
    is_violation: bool | None = None
    reason: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    citations: list[TrichDanDaKiemChung] = Field(default_factory=list)
    # Chỉ để ghi log / đánh giá (chunk_id, retrieval_method, score) — KHÔNG đưa ra API công khai.
    retrieval_debug: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _kiem_rang_buoc(self) -> "KetQuaDieuKhoan":
        _kiem_rang_buoc_danh_gia(
            self.assessment_status, self.risk_level, self.is_violation, self.confidence, self.citations
        )
        # Phụ lục A.5 bước 4: đã kiểm chứng mà không còn trích dẫn hợp lệ thì phải là INSUFFICIENT_EVIDENCE
        if self.assessment_status == "ASSESSED" and not self.citations:
            raise ValueError("ASSESSED phải có ít nhất 1 trích dẫn đã kiểm chứng")
        return self


# ---------- 3. Điều khoản sau khi tách hợp đồng ----------


class DieuKhoan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clause_no: int | None = None  # số "Điều 3" người dùng thấy; None nếu hợp đồng không đánh số
    content: str = Field(min_length=1)


# ---------- 4. Câu trả lời thô của LLM cho chat (Phụ lục A.2) ----------

ChatAnswerStatus = Literal["ANSWERED", "INSUFFICIENT_EVIDENCE", "OUT_OF_SCOPE"]


class LLMChatOutput(BaseModel):
    """Khuôn LLM bắt buộc trả về khi hỏi đáp theo điều khoản (API_CONTRACT Phụ lục A.2)."""

    model_config = ConfigDict(extra="forbid")

    answer_status: ChatAnswerStatus
    answer: str
    citations: list[LLMCitation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _kiem_rang_buoc(self) -> "LLMChatOutput":
        # Ràng buộc Phụ lục A.2: INSUFFICIENT_EVIDENCE và OUT_OF_SCOPE phải có citations rỗng.
        if self.answer_status != "ANSWERED" and self.citations:
            raise ValueError("INSUFFICIENT_EVIDENCE/OUT_OF_SCOPE thì citations phải rỗng")
        return self
