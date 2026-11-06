"""FACADE PHẦN AI — cửa duy nhất backend cần gọi để phân tích hợp đồng (task V5).

Backend (Celery task) chỉ cần:
    from app.services.ai_analysis import khoi_dong_ai, phan_tich_dieu_khoan, LLMUnavailableError

    khoi_dong_ai()                                   # 1 lần khi worker khởi động
    for dk in dieu_khoan:                            # dk từ clause_splitter.tach_dieu_khoan() (task G5)
        try:
            kq = phan_tich_dieu_khoan(dk.content, session.contract_type, dk.clause_no)
        except LLMUnavailableError as loi:           # → status = failed, error.code = loi.code
            ...
        # ghi kq vào analysis_clauses; mỗi kq.citations[i] → 1 dòng clause_citations

Bên trong: tìm luật (rag_service → hybrid_search) → ngưỡng điểm → LLM (llm_service) → kiểm chứng trích dẫn.
"""
import logging

from app.rag.config import RAG_MIN_SCORE
from app.rag.types import LegalContextItem
from app.schemas.llm import KetQuaDieuKhoan, LLMClauseOutput, TrichDanDaKiemChung
from app.services import llm_service, rag_service
from app.services.llm_service import LLMUnavailableError

__all__ = ["khoi_dong_ai", "phan_tich_dieu_khoan", "LLMUnavailableError"]

logger = logging.getLogger(__name__)

_DO_DAI_TRICH_DOAN = 500  # quote trong clause_citations: cắt nội dung Điều cho gọn


def khoi_dong_ai() -> None:
    """Gọi 1 lần khi Celery worker / server khởi động: nạp chỉ mục FAISS + model embedding."""
    rag_service.khoi_dong()


def _kiem_chung_tam(
    output: LLMClauseOutput, legal_context: list[LegalContextItem], *, clause: str, clause_no: int | None = None
) -> KetQuaDieuKhoan:
    """⚠️ BẢN TẠM của task G4 (Người Graph) — chỉ dùng khi app/services/citation_service.py CHƯA có hàm
    `kiem_chung` cùng chữ ký. Đúng quy tắc Phụ lục A.5:
      - bỏ mọi source_id không có trong legal_context (LLM bịa), bỏ trùng
      - ASSESSED mà không còn trích dẫn hợp lệ → INSUFFICIENT_EVIDENCE, xoá risk/violation/confidence
      - law / article / quote lấy từ legal_context (dữ liệu database), KHÔNG lấy chữ LLM viết
    """
    theo_ma = {d.source_id: d for d in legal_context}
    trich_dan: list[TrichDanDaKiemChung] = []
    da_co: set[str] = set()
    so_bia = 0
    for c in output.citations:
        d = theo_ma.get(c.source_id)
        if d is None:
            so_bia += 1
            continue
        if c.source_id in da_co:
            continue
        da_co.add(c.source_id)
        trich_dan.append(TrichDanDaKiemChung(
            legal_chunk_id=d.source_id, law=d.law, article=d.article, quote=d.content[:_DO_DAI_TRICH_DOAN],
        ))
    if so_bia:
        logger.warning("Bỏ %d trích dẫn LLM tự đưa ra (source_id không có trong legal_context)", so_bia)

    if output.assessment_status == "ASSESSED" and trich_dan:
        return KetQuaDieuKhoan(
            clause_no=clause_no, content=clause, assessment_status="ASSESSED",
            risk_level=output.risk_level, is_violation=output.is_violation,
            reason=output.reason, confidence=output.confidence, citations=trich_dan,
        )
    return KetQuaDieuKhoan(
        clause_no=clause_no, content=clause, assessment_status="INSUFFICIENT_EVIDENCE",
        reason=output.reason if output.assessment_status == "INSUFFICIENT_EVIDENCE"
        else "Không có căn cứ pháp lý hợp lệ trong kho để kết luận điều khoản này.",
    )


def _ham_kiem_chung():
    """Dùng citation_service.kiem_chung (task G4) nếu Người Graph đã viết; chưa có thì dùng bản tạm."""
    from app.services import citation_service

    return getattr(citation_service, "kiem_chung", None) or _kiem_chung_tam


def phan_tich_dieu_khoan(clause: str, contract_type: str, clause_no: int | None = None) -> KetQuaDieuKhoan:
    """Phân tích 1 điều khoản → kết quả đã kiểm chứng, khớp cột analysis_clauses + clause_citations.

    contract_type: 'labor' | 'lease'. Lỗi LLM → ném LLMUnavailableError (backend đặt status = failed).
    """
    legal_context = rag_service.lay_legal_context(clause, contract_type)
    debug = [
        {"chunk_id": d.source_id, "article": d.article, "retrieval_method": d.retrieval_method, "score": round(d.score, 4)}
        for d in legal_context
    ]

    diem_cao_nhat = max((d.score for d in legal_context if d.retrieval_method == "vector"), default=0.0)
    if not legal_context or (RAG_MIN_SCORE > 0 and diem_cao_nhat < RAG_MIN_SCORE):
        # Không đủ căn cứ trong kho → không gọi LLM (đỡ tốn tiền, không cho LLM đoán mò)
        return KetQuaDieuKhoan(
            clause_no=clause_no, content=clause, assessment_status="INSUFFICIENT_EVIDENCE",
            reason="Không tìm thấy Điều luật đủ liên quan trong kho để đánh giá điều khoản này.",
            retrieval_debug=debug,
        )

    output = llm_service.danh_gia_dieu_khoan(clause, legal_context)
    ket_qua = _ham_kiem_chung()(output, legal_context, clause=clause, clause_no=clause_no)
    ket_qua.retrieval_debug = debug
    return ket_qua
