"""Kiểm chứng source_id do LLM trả về; loại trích dẫn bịa; làm giàu dữ liệu từ kho luật (task G4).

Quy tắc (API_CONTRACT mục 4 Bước 3 + Phụ lục A.5):
  - LLM chỉ được CHỌN source_id trong legal_context đã gửi; ID lạ → loại (đếm là "LLM bịa").
  - Loại xong mà không còn trích dẫn hợp lệ → INSUFFICIENT_EVIDENCE, risk/violation/confidence = null.
  - law / article / quote LUÔN lấy từ legal_context (dữ liệu database), KHÔNG lấy chữ LLM viết.
"""
import logging

from app.rag.types import LegalContextItem
from app.schemas.llm import KetQuaDieuKhoan, LLMClauseOutput, TrichDanDaKiemChung

logger = logging.getLogger(__name__)

__all__ = ["kiem_chung"]

DO_DAI_TRICH_DOAN = 500  # quote trong clause_citations: cắt nội dung Điều cho gọn

_THIEU_CAN_CU = "Không có căn cứ pháp lý hợp lệ trong kho để kết luận điều khoản này."


def kiem_chung(
    output: LLMClauseOutput,
    legal_context: list[LegalContextItem],
    *,
    clause: str,
    clause_no: int | None = None,
) -> KetQuaDieuKhoan:
    """Kiểm chứng trích dẫn của LLM với tập legal_context đã gửi → kết quả cuối cho backend."""
    theo_ma = {d.source_id: d for d in legal_context}
    trich_dan: list[TrichDanDaKiemChung] = []
    da_co: set[str] = set()
    so_bia = 0
    for c in output.citations:
        d = theo_ma.get(c.source_id)
        if d is None:
            so_bia += 1
            continue
        if c.source_id in da_co:  # trùng → giữ 1
            continue
        da_co.add(c.source_id)
        trich_dan.append(
            TrichDanDaKiemChung(
                legal_chunk_id=d.source_id,
                law=d.law,
                article=d.article,
                quote=d.content[:DO_DAI_TRICH_DOAN],
            )
        )
    if so_bia:
        logger.warning("Bỏ %d trích dẫn LLM tự đưa ra (source_id không có trong legal_context)", so_bia)

    if output.assessment_status == "ASSESSED" and trich_dan:
        return KetQuaDieuKhoan(
            clause_no=clause_no,
            content=clause,
            assessment_status="ASSESSED",
            risk_level=output.risk_level,
            is_violation=output.is_violation,
            reason=output.reason,
            confidence=output.confidence,
            citations=trich_dan,
        )
    # Hết trích dẫn hợp lệ (hoặc LLM đã tự nói thiếu căn cứ) → không kết luận rủi ro
    return KetQuaDieuKhoan(
        clause_no=clause_no,
        content=clause,
        assessment_status="INSUFFICIENT_EVIDENCE",
        reason=output.reason if output.assessment_status == "INSUFFICIENT_EVIDENCE" else _THIEU_CAN_CU,
    )
