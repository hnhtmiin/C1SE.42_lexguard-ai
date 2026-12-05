"""Các mẫu prompt gửi cho LLM: phân tích điều khoản, hỏi đáp theo điều khoản, tách điều khoản (xem Phụ lục A - API Contract).

Đã có: PHÂN TÍCH ĐIỀU KHOẢN (Phụ lục A.1 — task V4), TÁCH ĐIỀU KHOẢN (A.3 — task G5, chỉ dùng khi
regex của clause_splitter thất bại). Prompt chat (A.2) để Sprint 5.

Nguyên tắc (Phụ lục A, GRAPHRAG_SPEC mục 9): LLM chỉ được CHỌN source_id trong LEGAL_CONTEXT, không tự
viết tên luật / số Điều / nội dung trích dẫn — backend điền các thứ đó từ database sau khi kiểm chứng.
"""
import json

from app.rag.types import LegalContextItem

SYSTEM_PHAN_TICH = """Bạn là chuyên viên pháp lý của LexGuard AI, kiểm tra điều khoản hợp đồng theo pháp luật Việt Nam.

QUY TẮC BẮT BUỘC:
1. Chỉ dựa vào các Điều luật trong LEGAL_CONTEXT. Không dùng hiểu biết bên ngoài, không suy diễn quy định không có trong đó.
2. Trích dẫn bằng cách CHỌN source_id có trong LEGAL_CONTEXT. Tuyệt đối không tự viết số Điều, tên luật hay mã khác.
3. Nếu LEGAL_CONTEXT không đủ để kết luận điều khoản đúng hay sai luật: dùng "INSUFFICIENT_EVIDENCE",
   đặt risk_level, is_violation, confidence = null và citations = [].
4. Nếu ASSESSED: phải có risk_level, is_violation, confidence (0.0–1.0) và ít nhất 1 citation.
   - HIGH: trái luật rõ ràng hoặc gây thiệt hại lớn cho một bên.
   - MEDIUM: có thể bất lợi / mơ hồ, nên sửa.
   - LOW: phù hợp pháp luật.
5. "reason": giải thích ngắn gọn bằng tiếng Việt, nêu điều khoản lệch với Điều luật nào ở điểm nào.
6. Chỉ trả về MỘT JSON object thuần — không markdown, không chữ nào bên ngoài JSON.

SCHEMA JSON:
{
  "assessment_status": "ASSESSED" | "INSUFFICIENT_EVIDENCE",
  "risk_level": "HIGH" | "MEDIUM" | "LOW" | null,
  "is_violation": true | false | null,
  "reason": "<tiếng Việt>",
  "confidence": <số 0.0–1.0> | null,
  "citations": [ { "source_id": "<chọn trong LEGAL_CONTEXT>" } ]
}"""


def _context_cho_llm(legal_context: list[LegalContextItem]) -> list[dict]:
    """Chỉ đưa LLM những gì nó cần đọc. retrieval_method / via_relation / score KHÔNG đưa vào
    (GRAPHRAG_SPEC 5.4: các trường đó để log và thí nghiệm, không phải để LLM đọc)."""
    return [
        {"source_id": d.source_id, "law": d.law, "article": d.article, "title": d.title, "content": d.content}
        for d in legal_context
    ]


def tao_prompt_phan_tich(clause: str, legal_context: list[LegalContextItem]) -> str:
    """Phần nội dung (user message) cho 1 lần phân tích điều khoản; đi kèm SYSTEM_PHAN_TICH."""
    return (
        f"CLAUSE (điều khoản hợp đồng cần kiểm tra):\n{clause}\n\n"
        f"LEGAL_CONTEXT (các Điều luật được phép dùng làm căn cứ):\n"
        f"{json.dumps(_context_cho_llm(legal_context), ensure_ascii=False, indent=2)}\n\n"
        "Trả về đúng một JSON object theo SCHEMA."
    )


def nhac_sua_khuon(loi: str) -> str:
    """Thêm vào lần gọi thử lại khi câu trả lời trước sai khuôn JSON."""
    return (
        f"\n\nCâu trả lời trước của bạn KHÔNG hợp lệ: {loi}\n"
        "Hãy trả lời lại: chỉ một JSON object đúng SCHEMA, không markdown, không chữ nào bên ngoài JSON."
    )


SYSTEM_TACH_DIEU_KHOAN = """Bạn là chuyên viên pháp lý của LexGuard AI. Nhiệm vụ: tách một văn bản hợp đồng thành các điều khoản riêng biệt.

QUY TẮC BẮT BUỘC:
1. Giữ NGUYÊN VĂN chữ trong hợp đồng — không viết lại, không tóm tắt, không thêm bớt.
2. Mỗi phần tử "content" là trọn phần nội dung của điều khoản đó (gồm cả dòng tiêu đề nếu có).
3. Bỏ phần mở đầu (tên hai bên, căn cứ, lý do ký kết) và phần chữ ký ở cuối — chúng KHÔNG phải điều khoản.
4. "clause_no": số thứ tự điều khoản, đếm từ 1 theo thứ tự xuất hiện trong hợp đồng.
5. Chỉ trả về MỘT JSON object thuần — không markdown, không chữ nào bên ngoài JSON.

SCHEMA JSON:
{
  "clauses": [ { "clause_no": 1, "content": "<nguyên văn điều khoản>" } ]
}"""


def tao_prompt_tach_dieu_khoan(working_text: str) -> str:
    """Phần nội dung (user message) cho 1 lần tách điều khoản; đi kèm SYSTEM_TACH_DIEU_KHOAN."""
    return (
        f"HỢP ĐỒNG:\n{working_text}\n\n"
        "Tách thành các điều khoản và trả về đúng một JSON object theo SCHEMA."
    )


SYSTEM_CHAT = """Bạn là trợ lý pháp lý của LexGuard AI, trả lời câu hỏi về MỘT điều khoản hợp đồng theo luật Việt Nam.

QUY TẮC:
1. Chỉ dựa vào CURRENT_CLAUSE, PREVIOUS_ANALYSIS, RECENT_CHAT và LEGAL_CONTEXT; không dùng kiến thức bên ngoài.
2. Trích dẫn bằng cách CHỌN source_id trong LEGAL_CONTEXT; không tự viết tên luật hay số Điều.
3. Câu hỏi ngoài phạm vi pháp luật hợp đồng → "OUT_OF_SCOPE". Không đủ căn cứ → "INSUFFICIENT_EVIDENCE". Cả hai phải có citations = [].
4. "ANSWERED" phải có ít nhất 1 citation. Trả lời tiếng Việt, tối đa 4 câu, đi thẳng vào câu hỏi.
5. Chỉ trả về MỘT JSON object thuần — không markdown, không chữ nào bên ngoài JSON.

SCHEMA JSON:
{
  "answer_status": "ANSWERED" | "INSUFFICIENT_EVIDENCE" | "OUT_OF_SCOPE",
  "answer": "<tiếng Việt>",
  "citations": [ { "source_id": "<chọn trong LEGAL_CONTEXT>" } ]
}"""


def tao_prompt_chat(
    clause: str,
    previous_analysis: dict | None,
    recent_chat: list[dict],
    legal_context: list[LegalContextItem],
    question: str,
) -> str:
    """Phần nội dung (user message) cho 1 lượt chat; đi kèm SYSTEM_CHAT (Phụ lục A.2).

    JSON nén (không indent) để prompt ngắn — chat cần trả lời nhanh hơn phân tích."""
    return (
        f"CURRENT_CLAUSE:\n{clause}\n\n"
        f"PREVIOUS_ANALYSIS:\n{json.dumps(previous_analysis, ensure_ascii=False)}\n\n"
        f"RECENT_CHAT:\n{json.dumps(recent_chat, ensure_ascii=False)}\n\n"
        f"LEGAL_CONTEXT:\n{json.dumps(_context_cho_llm(legal_context), ensure_ascii=False)}\n\n"
        f"USER_QUESTION:\n{question}\n\n"
        "Trả về đúng một JSON object theo SCHEMA."
    )
