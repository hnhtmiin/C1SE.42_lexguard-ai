"""Cầu nối Analysis → GraphRAG: nhận một điều khoản, gọi rag/hybrid_search.py
(FAISS tìm ngữ nghĩa + Neo4j mở rộng theo quan hệ), trả về legal_context.

Task V3. Hai hàm:
  - khoi_dong(): nạp chỉ mục FAISS + model embedding MỘT LẦN khi worker/server khởi động.
  - lay_legal_context(clause, contract_type): loại hợp đồng → loại luật → hybrid_search.
"""
import logging

from app.rag import vector_store
from app.rag.config import CONTRACT_TYPE_TO_LAW_TYPES
from app.rag.hybrid_search import hybrid_search
from app.rag.types import LegalContextItem

logger = logging.getLogger(__name__)

_da_khoi_dong = False


def khoi_dong() -> None:
    """Gọi 1 lần khi Celery worker / server khởi động — KHÔNG gọi trong vòng lặp điều khoản.

    Nạp chỉ mục (từ file nếu còn hợp lệ, không thì dựng lại) và nạp sẵn model embedding, để điều
    khoản đầu tiên không phải chờ nạp model (~10 giây với Qwen3). Gọi nhiều lần cũng chỉ chạy 1 lần.
    """
    global _da_khoi_dong
    if _da_khoi_dong:
        return
    trang_thai = vector_store.build_index()
    vector_store._get_model()  # nạp model ngay bây giờ thay vì ở lần search đầu
    _da_khoi_dong = True
    logger.info("RAG đã khởi động: chỉ mục %s", trang_thai)


def lay_legal_context(clause: str, contract_type: str) -> list[LegalContextItem]:
    """Tìm Điều luật làm căn cứ cho 1 điều khoản, CHỈ trong bộ luật ứng với loại hợp đồng.

    contract_type: 'labor' | 'lease' (người dùng chọn khi tải hợp đồng lên — API_CONTRACT).
    """
    if contract_type not in CONTRACT_TYPE_TO_LAW_TYPES:
        raise ValueError(
            f"contract_type '{contract_type}' không hợp lệ — chỉ nhận {sorted(CONTRACT_TYPE_TO_LAW_TYPES)}"
        )
    khoi_dong()  # an toàn nếu backend quên gọi trước; đã khởi động thì không làm gì
    return hybrid_search(clause, CONTRACT_TYPE_TO_LAW_TYPES[contract_type])
