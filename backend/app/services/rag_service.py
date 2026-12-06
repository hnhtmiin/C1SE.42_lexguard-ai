"""Cầu nối Analysis → GraphRAG: nhận một điều khoản, gọi rag/hybrid_search.py
(FAISS tìm ngữ nghĩa + Neo4j mở rộng theo quan hệ), trả về legal_context.

Task V3. Hai hàm:
  - khoi_dong(): nạp chỉ mục FAISS + model embedding MỘT LẦN khi worker/server khởi động.
  - lay_legal_context(clause, contract_type): loại hợp đồng → loại luật → hybrid_search.
"""
import logging
import re

from app.rag import vector_store
from app.rag.config import CONTRACT_TYPE_TO_LAW_TYPES, RAG_MAX_CONTEXT
from app.rag.hybrid_search import hybrid_search
from app.rag.types import LegalContextItem

logger = logging.getLogger(__name__)

_da_khoi_dong = False

# Tách câu để truy vấn: hết câu (.;) hoặc xuống dòng.
_TACH_CAU = re.compile(r"(?<=[.;])\s+|\n+")


def _tach_cau(text: str) -> list[str]:
    """Tách điều khoản thành từng câu — đơn vị truy vấn đủ nhỏ để embedding không bị loãng."""
    return [p.strip() for p in _TACH_CAU.split(text) if len(p.strip()) >= 25]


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
    loai_luat = CONTRACT_TYPE_TO_LAW_TYPES[contract_type]

    # Truy vấn cả điều dài làm embedding loãng: câu chung chung (chấm dứt HĐ, phụ lục…)
    # lấn át câu nêu vi phạm. Truy vấn riêng từng câu rồi cộng điểm theo thứ hạng (RRF,
    # 1/(60+thứ hạng)) → điều luật khớp BẤT KỲ câu nào cũng lọt, không bị câu khác dìm.
    # shortcut: tối đa 40 câu/điều để giới hạn độ trễ; nâng khi cần.
    cau = _tach_cau(clause)
    if len(cau) <= 1:
        return hybrid_search(clause, loai_luat)

    diem: dict[str, float] = {}
    items: dict[str, LegalContextItem] = {}
    for mot_cau in cau[:40]:
        for thu_hang, item in enumerate(hybrid_search(mot_cau, loai_luat), start=1):
            diem[item.source_id] = diem.get(item.source_id, 0.0) + 1.0 / (60 + thu_hang)
            items.setdefault(item.source_id, item)
    top = sorted(diem.items(), key=lambda x: -x[1])[:RAG_MAX_CONTEXT]
    return [items[sid] for sid, _ in top]
