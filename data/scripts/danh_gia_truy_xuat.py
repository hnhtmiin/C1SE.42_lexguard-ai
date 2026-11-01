"""Bộ đánh giá phần TÌM LUẬT (task V7): so "chỉ vector" với "vector + graph", và gợi ý ngưỡng điểm.

Cần Docker (PostgreSQL + Neo4j đã chạy graph_builder) và chỉ mục FAISS (tự dựng nếu thiếu).
Chạy từ thư mục backend/:
    python ../data/scripts/danh_gia_truy_xuat.py                       # mặc định 2 bộ nhãn bên dưới
    python ../data/scripts/danh_gia_truy_xuat.py ../data/evaluation/labels/<file>.json ...

Đo cho từng loại hợp đồng:
  - vector@3   : Điều đúng nằm trong 3 kết quả vector (chế độ không graph)
  - MRR vector : trung bình 1/hạng của Điều đúng
  - hybrid     : Điều đúng nằm trong danh sách hybrid (≤ RAG_MAX_CONTEXT Điều) — đúng thứ LLM sẽ đọc
  - graph cứu  : số câu vector@3 trượt nhưng hybrid có (graph bổ sung được)
Ngưỡng: điểm vector top-1 của câu CÓ Điều phù hợp vs câu KHÔNG có (nhãn expected = []).
Luôn ghi rõ EMBEDDING_MODEL khi báo cáo số liệu.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
import os  # noqa: E402

os.chdir(_BACKEND_DIR)

from app.rag import vector_store  # noqa: E402
from app.rag.config import CONTRACT_TYPE_TO_LAW_TYPES, EMBEDDING_MODEL, RAG_MAX_CONTEXT  # noqa: E402
from app.rag.danh_gia import chon_nguong, chuan_hoa_nhan, hang_trung  # noqa: E402
from app.rag.hybrid_search import hybrid_search  # noqa: E402

_NHAN_MAC_DINH = [
    Path(__file__).resolve().parents[1] / "evaluation" / "labels" / "rag_queries_week1.json",
    Path(__file__).resolve().parents[1] / "evaluation" / "labels" / "rag_queries_mau_bo_sung.json",
]


def doc_nhan(paths: list[Path]) -> list[dict]:
    ds = []
    for p in paths:
        du_lieu = json.loads(p.read_text(encoding="utf-8"))
        items = du_lieu["items"] if isinstance(du_lieu, dict) else du_lieu
        ds += [chuan_hoa_nhan(it) for it in items]
    return ds


def main() -> int:
    paths = [Path(a).resolve() for a in sys.argv[1:]] or _NHAN_MAC_DINH
    nhan = doc_nhan(paths)
    print(f"Model embedding: {EMBEDDING_MODEL} | RAG_MAX_CONTEXT = {RAG_MAX_CONTEXT}")
    print("build_index():", vector_store.build_index())
    print(f"{len(nhan)} câu từ: {', '.join(p.name for p in paths)}\n")

    tk = defaultdict(lambda: defaultdict(float))
    diem_trong, diem_ngoai = [], []
    for it in nhan:
        law_types = CONTRACT_TYPE_TO_LAW_TYPES[it["contract_type"]]
        chi_vector = hybrid_search(it["query"], law_types, dung_graph=False)
        lai = hybrid_search(it["query"], law_types, dung_graph=True)
        top1 = chi_vector[0].score if chi_vector else 0.0

        if not it["expected"]:
            diem_ngoai.append(top1)
            tk[it["contract_type"]]["ngoai_kho"] += 1
            continue
        diem_trong.append(top1)
        t = tk[it["contract_type"]]
        t["n"] += 1
        hang = hang_trung([(d.law_type, d.article) for d in chi_vector[:3]], it["expected"])
        co_lai = hang_trung([(d.law_type, d.article) for d in lai], it["expected"]) is not None
        t["vector3"] += hang is not None
        t["mrr"] += 1 / hang if hang else 0
        t["hybrid"] += co_lai
        t["graph_cuu"] += co_lai and hang is None
        t["so_dieu"] += len(lai)

    print("| Loại hợp đồng | Số câu có đáp án | vector@3 | MRR vector | hybrid (≤8 Điều) | graph cứu | TB số Điều đưa LLM | Câu ngoài kho |")
    print("|---|---|---|---|---|---|---|---|")
    for ct, t in sorted(tk.items()):
        n = t["n"] or 1
        print(f"| {ct} | {int(t['n'])} | {int(t['vector3'])}/{int(t['n'])} ({t['vector3']/n:.1%}) | {t['mrr']/n:.3f} | "
              f"{int(t['hybrid'])}/{int(t['n'])} ({t['hybrid']/n:.1%}) | {int(t['graph_cuu'])} | {t['so_dieu']/n:.1f} | {int(t['ngoai_kho'])} |")

    ng = chon_nguong(diem_trong, diem_ngoai)
    print(f"\nĐiểm vector top-1 — câu CÓ Điều phù hợp: min {min(diem_trong, default=0):.3f} / "
          f"TB {sum(diem_trong)/max(len(diem_trong),1):.3f}; câu NGOÀI kho: max {max(diem_ngoai, default=0):.3f} / "
          f"TB {sum(diem_ngoai)/max(len(diem_ngoai),1):.3f}")
    print(f"Ngưỡng gợi ý RAG_MIN_SCORE = {ng['nguong']}: giữ {ng['giu_trong_kho']}/{len(diem_trong)} câu có căn cứ, "
          f"chặn {ng['chan_ngoai_kho']}/{len(diem_ngoai)} câu ngoài kho (đúng {ng['ti_le_dung']:.1%}).")
    print("→ Chỉ đặt vào .env khi bộ nhãn là nhãn THẬT (task G6) và đủ lớn; với nhãn mẫu hiện tại chỉ để tham khảo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
