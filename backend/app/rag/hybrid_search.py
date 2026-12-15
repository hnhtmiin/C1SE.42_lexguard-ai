"""Tìm kiếm lai: chạy vector search + graph search, gộp kết quả theo thuật toán trong GRAPHRAG_SPEC.md (ưu tiên graph, khử trùng, chặn trần).

Bám đúng giả mã GRAPHRAG_SPEC.md mục 5.2 (task V2):
  1. VECTOR  — vector_store.search() có lọc loại luật                       → rank_group = 2
  2. GRAPH   — mỗi kết quả vector mở rộng 1-hop qua graph_search.tim_lien_quan() → rank_group = 1
               (VAN AN TOÀN, spec mục 8: Neo4j lỗi / chưa có → chỉ dùng vector, KHÔNG báo lỗi)
  3. GỘP     — khử trùng theo chunk_id, sắp (rank_group tăng, score giảm), cắt RAG_MAX_CONTEXT
  4. NỘI DUNG — lấy nội dung + tên luật từ PostgreSQL (legal_repository) → list[LegalContextItem]

Chạy thử từ thư mục backend/ (cần Docker):
    python -m app.rag.hybrid_search "Thời gian thử việc 90 ngày" --contract-type labor
    python -m app.rag.hybrid_search "Thời gian thử việc 90 ngày" --khong-graph
"""
import logging
from collections.abc import Iterable
from datetime import date

from app.rag import vector_store
from app.rag.config import RAG_GRAPH_PER_NODE, RAG_MAX_CONTEXT, RAG_VECTOR_TOP_K
from app.rag.types import LegalContextItem
from app.repositories import legal_repository

logger = logging.getLogger(__name__)


def _mo_rong_graph(chunk_id: str, gioi_han: int):
    """Gọi graph_search.tim_lien_quan(). Import trễ trong hàm để cả lỗi import (thiếu thư viện neo4j)
    cũng rơi vào van an toàn, không làm hỏng việc import hybrid_search."""
    from app.rag import graph_search

    return graph_search.tim_lien_quan(chunk_id, gioi_han)


def hybrid_search(
    clause: str,
    law_types: str | Iterable[str] | None = None,
    dung_graph: bool = True,
    as_of_date: date | None = None,
) -> list[LegalContextItem]:
    """Tìm các Điều luật làm căn cứ cho 1 điều khoản hợp đồng.

    law_types: loại luật được phép ('labor', 'civil' hoặc danh sách) — thường lấy từ
               CONTRACT_TYPE_TO_LAW_TYPES[contract_type]. None = mọi bộ luật.
    dung_graph: False = chỉ vector (để đo so sánh vector / vector + graph — task V7).
    as_of_date: ngày xét hiệu lực luật (mặc định hôm nay) — chuyển xuống vector_store.search.
    Trả về tối đa RAG_MAX_CONTEXT Điều, Điều từ graph đứng trước.
    """
    duoc_phep = None if law_types is None else ({law_types} if isinstance(law_types, str) else set(law_types))

    # ===== Giai đoạn 1: VECTOR =====
    ket_qua: list[dict] = []
    da_thay: set[str] = set()
    vector_hits = vector_store.search(clause, k=RAG_VECTOR_TOP_K, law_type=law_types, as_of_date=as_of_date)
    for chunk_id, score in vector_hits:
        ket_qua.append({"chunk_id": chunk_id, "retrieval_method": "vector", "score": score, "rank_group": 2})
        da_thay.add(chunk_id)

    # ===== Giai đoạn 2: GRAPH (1-hop, có van an toàn) =====
    if dung_graph:
        for chunk_id_goc, score_goc in vector_hits:
            try:
                lien_quan = _mo_rong_graph(chunk_id_goc, RAG_GRAPH_PER_NODE)
            except Exception as loi:  # Neo4j tắt / lỗi mạng / thiếu thư viện → chỉ dùng vector
                logger.warning("Graph search không dùng được, chỉ dùng vector: %s", loi)
                break  # đã lỗi thì không thử tiếp cho các Điều còn lại (tránh chờ timeout nhiều lần)
            for node in lien_quan:
                if node["chunk_id"] in da_thay:
                    continue  # khử trùng: vector đã thấy thì giữ bản vector
                ket_qua.append({
                    "chunk_id": node["chunk_id"],
                    "retrieval_method": "graph",
                    "score": score_goc,  # kế thừa điểm của Điều gốc (spec 5.2)
                    "rank_group": 1,  # graph ưu tiên hơn vector (spec 5.3)
                    "via_relation": node["loai_quan_he"],
                    "expanded_from": chunk_id_goc,
                })
                da_thay.add(node["chunk_id"])

    # ===== Giai đoạn 3: XẾP HẠNG + CHẶN TRẦN =====
    ket_qua.sort(key=lambda m: (m["rank_group"], -m["score"]))
    ket_qua = ket_qua[:RAG_MAX_CONTEXT]

    # ===== Giai đoạn 4: NỘI DUNG GỐC TỪ POSTGRESQL =====
    noi_dung = legal_repository.lay_dieu_theo_ids([m["chunk_id"] for m in ket_qua])
    dau_ra: list[LegalContextItem] = []
    for m in ket_qua:
        dieu = noi_dung.get(m["chunk_id"])
        if dieu is None:
            logger.warning(
                "chunk_id %s không có trong PostgreSQL — FAISS/Neo4j chưa dựng lại sau khi nạp luật? (chạy build_graph)",
                m["chunk_id"],
            )
            continue
        if duoc_phep is not None and dieu["law_type"] not in duoc_phep:
            continue  # phòng thủ: graph chỉ nối trong cùng bộ luật nên lẽ ra không xảy ra
        dau_ra.append(LegalContextItem(
            source_id=m["chunk_id"],
            law=dieu["law"],
            law_type=dieu["law_type"],
            article=dieu["article_number"],
            title=dieu["title"],
            content=dieu["content"],
            retrieval_method=m["retrieval_method"],
            score=m["score"],
            via_relation=m.get("via_relation"),
            expanded_from=m.get("expanded_from"),
        ))
    return dau_ra


if __name__ == "__main__":
    import argparse
    import sys

    from app.rag.config import CONTRACT_TYPE_TO_LAW_TYPES

    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(description="Chạy thử hybrid search cho 1 điều khoản")
    p.add_argument("clause")
    p.add_argument("--contract-type", default="labor", choices=sorted(CONTRACT_TYPE_TO_LAW_TYPES))
    p.add_argument("--khong-graph", action="store_true", help="chỉ dùng vector")
    a = p.parse_args()

    print("build_index():", vector_store.build_index())
    ds = hybrid_search(a.clause, CONTRACT_TYPE_TO_LAW_TYPES[a.contract_type], dung_graph=not a.khong_graph)
    print(f"\n{len(ds)} Điều (tối đa {RAG_MAX_CONTEXT}) cho: {a.clause}")
    for i, d in enumerate(ds, 1):
        nguon = f"graph ← {d.via_relation}" if d.retrieval_method == "graph" else "vector"
        print(f"{i:>2}. {d.article:<9} {d.law:<24} {nguon:<20} {d.score:.3f}  {d.title or ''}")
