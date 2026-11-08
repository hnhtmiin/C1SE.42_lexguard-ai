"""Hợp đồng giao diện của phần truy xuất luật (Vector + Graph + Hybrid) — task C0.

Mọi module trong app/rag/ trao đổi dữ liệu theo các kiểu ở đây; không tự định nghĩa lại hình dạng dữ
liệu ở chỗ khác. Đổi một trường ở đây = đổi giao diện giữa Người RAG/Vector và Người Graph → phải báo
nhau và merge ngay (TRACK-B-HOAN-THIEN-AI.md mục 10).
"""
from typing import Literal, TypeAlias, TypedDict

from pydantic import BaseModel, ConfigDict, model_validator

# Khớp enum law_type của bảng legal_documents ('labor' | 'civil') — xem app/models/legal.py.
LawType = Literal["labor", "civil"]

# Điều luật được tìm ra bằng cách nào (GRAPHRAG_SPEC.md mục 5.4).
RetrievalMethod = Literal["vector", "graph"]

# Một kết quả của vector_store.search(): (chunk_id, score).
# score = cosine similarity (vector đã chuẩn hoá), càng gần 1 càng giống nghĩa.
VectorHit: TypeAlias = tuple[str, float]


class GraphHit(TypedDict):
    """Một kết quả của graph_search.tim_lien_quan() — đúng các cột câu Cypher GRAPHRAG_SPEC.md mục 6.3."""

    chunk_id: str
    article_number: str  # "Điều 24"
    loai_quan_he: str  # "REFERENCES"


class LegalContextItem(BaseModel):
    """Một Điều luật đưa cho LLM làm căn cứ — đầu ra của hybrid_search (GRAPHRAG_SPEC.md mục 5.4).

    So với spec 5.4, có thêm `law` và `law_type`: kho đã có 2 bộ luật nên "Điều 25" không đủ để biết là
    Điều nào (lỗi L8).
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str  # = chunk_id = legal_chunks.id
    law: str  # tên bộ luật, vd "Bộ luật Lao động 2019"
    law_type: LawType
    article: str  # "Điều 25"
    title: str | None = None
    content: str
    retrieval_method: RetrievalMethod
    score: float  # điểm vector; Điều lấy từ graph kế thừa điểm của Điều gốc
    via_relation: str | None = None  # chỉ có khi retrieval_method = "graph", vd "REFERENCES"
    expanded_from: str | None = None  # chỉ có khi retrieval_method = "graph": chunk_id Điều gốc

    @model_validator(mode="after")
    def _kiem_nguon_goc(self) -> "LegalContextItem":
        if self.retrieval_method == "graph":
            if not self.via_relation or not self.expanded_from:
                raise ValueError("Điều lấy từ graph phải có via_relation và expanded_from")
        elif self.via_relation is not None or self.expanded_from is not None:
            raise ValueError("Điều lấy từ vector không được có via_relation / expanded_from")
        return self
