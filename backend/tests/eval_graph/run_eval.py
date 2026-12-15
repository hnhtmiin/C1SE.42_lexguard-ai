"""Đo vector-only vs hybrid (có graph) trên bộ câu hỏi thiết kế riêng cho dẫn chiếu.

KHÔNG gọi LLM — chỉ đo ở tầng retrieval (điều luật nào lọt vào context).
KHÔNG sửa logic production: vector-only gọi thẳng vector_store.search(), hybrid gọi
đúng hybrid_search() của app.

3 cấu hình mỗi câu:
  1. vector@3 — top-3 FAISS (baseline eval cũ V7)
  2. vector@N — top-N FAISS với N = RAG_MAX_CONTEXT (baseline CÙNG ngân sách context)
  3. hybrid   — pipeline đầy đủ (vector seed + graph 1-hop + cắt trần)

Chạy từ thư mục backend/ (cần Docker: PostgreSQL + Neo4j; model embedding đã cache):
    .venv/bin/python tests/eval_graph/gen_refs_pairs.py   # nếu chưa có refs_pairs.json
    .venv/bin/python tests/eval_graph/run_eval.py [--laps 2]
Kết quả: tests/eval_graph/out/ket_qua_chi_tiet.csv + ket_qua_tong_hop.md
"""
import argparse
import csv
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
_BACKEND = HERE.parents[1]
_REPO = _BACKEND.parent
sys.path.insert(0, str(_BACKEND))
sys.stdout.reconfigure(encoding="utf-8")

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models.legal import LegalChunk, LegalDocument  # noqa: E402
from app.rag import vector_store  # noqa: E402
from app.rag.config import (  # noqa: E402
    CONTRACT_TYPE_TO_LAW_TYPES,
    EMBEDDING_MODEL,
    RAG_GRAPH_PER_NODE,
    RAG_MAX_CONTEXT,
    RAG_VECTOR_TOP_K,
)
from app.rag.hybrid_search import hybrid_search  # noqa: E402

TEN_GOI_TAT = {"labor": "LĐ", "civil": "DS"}  # LĐ-Đ36 = Bộ luật Lao động Điều 36


def _ten(luat: str, dieu: int) -> str:
    return f"{TEN_GOI_TAT[luat]}-Đ{dieu}"


def _so(article_number: str) -> int:
    return int(re.search(r"\d+", article_number).group(0))


def nap_danh_muc() -> tuple[dict[tuple[str, int], str], dict[str, tuple[str, int]]]:
    """Tra cứu 2 chiều từ PostgreSQL (giống danh_gia.py: khớp theo CẶP (law_type, số điều)).

    KHÔNG tính chunk_id bằng ma_dieu(): DB/FAISS/Neo4j đang chạy có thể dựng từ
    bản load_laws trước-C1 (id ngẫu nhiên) — query trực tiếp là đúng với mọi thế hệ id.
    """
    res, muc = {}, {}
    db = SessionLocal()
    try:
        rows = db.execute(
            select(LegalChunk.id, LegalChunk.article_number, LegalDocument.law_type)
            .join(LegalDocument, LegalDocument.id == LegalChunk.legal_document_id)
        ).all()
    finally:
        db.close()
    for cid, article_number, law_type in rows:
        muc[str(cid)] = (law_type, _so(article_number))
        res[(law_type, _so(article_number))] = str(cid)
    return res, muc


def do_bac_canh() -> dict[tuple[str, int], int]:
    """Bậc (in+out) của mỗi điều trong graph REFERENCES, từ refs_pairs.json."""
    pairs = json.load(open(HERE / "refs_pairs.json", encoding="utf-8"))
    bac = defaultdict(int)
    for p in pairs:
        bac[(p["luat"], p["tu_dieu"])] += 1
        bac[(p["luat"], p["den_dieu"])] += 1
    return dict(bac), len(pairs)


def _recall(gold: set, ket_qua: set) -> float:
    return len(gold & ket_qua) / len(gold) if gold else 0.0


def _precision(gold: set, ket_qua: set) -> float:
    return len(gold & ket_qua) / len(ket_qua) if ket_qua else 0.0


def chay_mot_cau(case: dict, res: dict, muc: dict, laps: int) -> dict:
    q, ct = case["cau_hoi"], case["contract_type"]
    law_types = CONTRACT_TYPE_TO_LAW_TYPES[ct]
    gold = {res[(g["luat"], g["dieu"])] for g in case["gold"]}

    # Cấu hình 1+2: vector-only, gọi thẳng hàm production
    v3 = [cid for cid, _ in vector_store.search(q, k=RAG_VECTOR_TOP_K, law_type=law_types)]
    vN = [cid for cid, _ in vector_store.search(q, k=RAG_MAX_CONTEXT, law_type=law_types)]

    # Cấu hình 3: hybrid đầy đủ; chạy `laps` lần để đo độ ổn định (Cypher LIMIT không có ORDER BY)
    hybrid_lan = []
    for _ in range(laps):
        items = hybrid_search(q, law_types, dung_graph=True)
        hybrid_lan.append(items)
    hy = [i.source_id for i in hybrid_lan[0]]
    on_dinh = all([i.source_id for i in lan] == hy for lan in hybrid_lan)

    # Đường đi graph: seed -> node được cứu (để báo cáo A -> B)
    duong_di = [
        f"{muc.get(i.expanded_from, ('?', 0))[1]}->{muc.get(i.source_id, ('?', 0))[1]}"
        for i in hybrid_lan[0]
        if i.retrieval_method == "graph"
    ]

    s3, sN, sh = set(v3), set(vN), set(hy)
    return {
        "id": case["id"],
        "nhom": case["nhom"],
        "cau_hoi": q,
        "gold": sorted(_ten(*muc[c]) for c in gold),
        "v3": [_ten(*muc[c]) for c in v3],
        "vN": [_ten(*muc[c]) for c in vN],
        "hy": [_ten(*muc[c]) for c in hy],
        "duong_di_graph": duong_di,
        "on_dinh": on_dinh,
        "flags": {
            cfg: {"hit": bool(gold & s), "full": gold <= s, "recall": _recall(gold, s), "prec": _precision(gold, s)}
            for cfg, s in (("v3", s3), ("vN", sN), ("hy", sh))
        },
        "_gold_ids": gold, "_v3_ids": s3, "_vN_ids": sN, "_hy_ids": sh,
    }


def chan_doan_A(r: dict, case: dict, bac: dict, muc: dict) -> str:
    """Vì sao câu nhóm A không đạt full recall ở hybrid? (bước 4 kiểm tra hợp lệ)."""
    thieu = r["_gold_ids"] - r["_hy_ids"]
    if not thieu:
        return ""
    seed_gold = r["_gold_ids"] & r["_v3_ids"]
    phan = []
    if not seed_gold:
        phan.append("Điều gold không lọt top-3 vector → graph không được kích hoạt (không có seed)")
    else:
        lon = [
            f"{_ten(g['luat'], g['dieu'])} bậc {bac.get((g['luat'], g['dieu']), 0)}>{RAG_GRAPH_PER_NODE}"
            for g in case["gold"]
            if bac.get((g["luat"], g["dieu"]), 0) > RAG_GRAPH_PER_NODE
        ]
        if lon:
            phan.append(f"nguy cơ bị cắt bởi LIMIT {RAG_GRAPH_PER_NODE}: " + "; ".join(lon))
    phan.append("thiếu trong hybrid: " + ",".join(sorted(_ten(*muc[c]) for c in thieu)))
    return "; ".join(phan)



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--laps", type=int, default=2, help="số lần chạy hybrid mỗi câu để đo độ ổn định")
    a = ap.parse_args()

    versions, muc = nap_danh_muc()
    bac, so_canh = do_bac_canh()
    cases = json.load(open(HERE / "eval_cases.json", encoding="utf-8"))["cases"]

    t0 = time.time()
    print("build_index():", vector_store.build_index())

    # Kiểm tra nhãn không trỏ vào id chết
    tap_id = set(vector_store._chunk_ids)
    loi = []
    for c in cases:
        for g in c["gold"]:
            cid = versions.get((g["luat"], g["dieu"]))
            if cid is None or cid not in tap_id:
                loi.append(f"{c['id']}: {_ten(g['luat'], g['dieu'])}")
    if loi:
        print("LỖI: nhãn gold trỏ vào chunk_id không có trong FAISS index:", loi)
        print("→ Chạy lại build_graph.py (nạp luật + dựng chỉ mục) rồi thử lại.")
        sys.exit(1)

    # Kiểm tra cạnh của nhóm A/C thật sự tồn tại trong refs_pairs
    cap = {(p["luat"], p["tu_dieu"], p["den_dieu"]) for p in json.load(open(HERE / "refs_pairs.json", encoding="utf-8"))}
    thieu_canh = []
    for c in cases:
        for canh in c.get("canh", []):
            tu, den = (int(x) for x in canh.split("->"))
            lt = next(g["luat"] for g in c["gold"])
            if (lt, tu, den) not in cap:
                thieu_canh.append(f"{c['id']}: {canh}")
    if thieu_canh:
        print("LỖI: câu hỏi phụ thuộc cạnh KHÔNG tồn tại trong refs_pairs.json → LOẠI:", thieu_canh)
        sys.exit(1)

    ket_qua = []
    for i, c in enumerate(cases, 1):
        r = chay_mot_cau(c, versions, muc, a.laps)
        # Cờ too_easy (bước 4.1): nhóm A mà vector@3 đã đủ gold → không tính làm bằng chứng cho graph
        r["too_easy"] = c["nhom"] == "A" and r["flags"]["v3"]["full"]
        r["rescued"] = r["flags"]["hy"]["full"] and not r["flags"]["vN"]["full"]
        r["hurt"] = r["flags"]["vN"]["full"] and not r["flags"]["hy"]["full"]
        # Cờ giới hạn 2 láng giềng (bước 4.4): gold seed có bậc > RAG_GRAPH_PER_NODE
        r["limit2"] = c["nhom"] == "A" and any(
            bac.get((g["luat"], g["dieu"]), 0) > RAG_GRAPH_PER_NODE for g in c["gold"]
        )
        r["chan_doan"] = chan_doan_A(r, c, bac, muc) if c["nhom"] == "A" and not r["flags"]["hy"]["full"] else ""
        ket_qua.append(r)
        print(f"[{i}/{len(cases)}] {r['id']:4s} v3:{'FULL' if r['flags']['v3']['full'] else 'miss'} "
              f"vN:{'FULL' if r['flags']['vN']['full'] else 'miss'} hy:{'FULL' if r['flags']['hy']['full'] else 'miss'}"
              f"{'  RESCUED' if r['rescued'] else ''}{'  HURT' if r['hurt'] else ''}")

    # ===== CSV chi tiết =====
    out_dir = HERE / "out"
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "ket_qua_chi_tiet.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "nhom", "cau_hoi", "gold", "vector@3", f"vector@{RAG_MAX_CONTEXT}", "hybrid",
                    "duong_di_graph", "v3_full", "vN_full", "hy_full", "v3_recall", "vN_recall", "hy_recall",
                    "v3_precision", "vN_precision", "hy_precision", "too_easy", "rescued", "hurt",
                    "on_dinh_2_lan", "limit_2_lang_gieng", "chan_doan"])
        for r in ket_qua:
            fl = r["flags"]
            w.writerow([r["id"], r["nhom"], r["cau_hoi"], ";".join(r["gold"]), ";".join(r["v3"]),
                        ";".join(r["vN"]), ";".join(r["hy"]), ";".join(r["duong_di_graph"]),
                        fl["v3"]["full"], fl["vN"]["full"], fl["hy"]["full"],
                        f"{fl['v3']['recall']:.2f}", f"{fl['vN']['recall']:.2f}", f"{fl['hy']['recall']:.2f}",
                        f"{fl['v3']['prec']:.2f}", f"{fl['vN']['prec']:.2f}", f"{fl['hy']['prec']:.2f}",
                        r["too_easy"], r["rescued"], r["hurt"], r["on_dinh"], r["limit2"], r["chan_doan"]])

    # ===== Tổng hợp theo nhóm =====
    def tong(nhom: str) -> dict:
        rs = [r for r in ket_qua if r["nhom"] == nhom]
        t = {"n": len(rs)}
        for cfg in ("v3", "vN", "hy"):
            t[f"hit_{cfg}"] = sum(r["flags"][cfg]["hit"] for r in rs)
            t[f"full_{cfg}"] = sum(r["flags"][cfg]["full"] for r in rs)
            t[f"recall_{cfg}"] = sum(r["flags"][cfg]["recall"] for r in rs) / len(rs) if rs else 0
            t[f"prec_{cfg}"] = sum(r["flags"][cfg]["prec"] for r in rs) / len(rs) if rs else 0
        return t

    A, B, C = tong("A"), tong("B"), tong("C")
    rescued = [r for r in ket_qua if r["rescued"]]
    hurt = [r for r in ket_qua if r["hurt"]]
    too_easy = [r for r in ket_qua if r["too_easy"]]
    khong_on_dinh = [r["id"] for r in ket_qua if not r["on_dinh"]]

    md = []
    md.append("# Kết quả eval: vector-only vs hybrid (graph) — retrieval tầng context\n")
    md.append(f"- Chạy lúc: {time.strftime('%Y-%m-%d %H:%M:%S')} · thời gian: {time.time()-t0:.0f}s · máy: {sys.platform}")
    md.append(f"- EMBEDDING_MODEL: `{EMBEDDING_MODEL}` · RAG_VECTOR_TOP_K={RAG_VECTOR_TOP_K} · RAG_GRAPH_PER_NODE={RAG_GRAPH_PER_NODE} · RAG_MAX_CONTEXT={RAG_MAX_CONTEXT}")
    md.append(f"- Graph: {so_canh} cạnh REFERENCES (từ refs_pairs.json, khớp Neo4j) · số câu: A={A['n']}, B={B['n']}, C={C['n']}")
    md.append(f"- hybrid chạy {a.laps} lần/câu; câu có kết quả khác nhau giữa các lần: {khong_on_dinh or 'không'}")
    md.append("- LLM: KHÔNG gọi. Đo thuần retrieval, tất định (trừ Cypher LIMIT không ORDER BY).\n")
    md.append("## Bảng tổng hợp (full = full recall; recall/precision = trung bình nhóm)\n")
    md.append("| Nhóm | n | Cấu hình | Hit any | Full recall | Recall TB | Precision TB |")
    md.append("|---|---|---|---|---|---|---|")
    for ten, t in (("A (cần dẫn chiếu)", A), ("B (một điều là đủ)", B), ("C (gần cạnh, không cần)", C)):
        for cfg, nhan in (("v3", "vector@3"), ("vN", f"vector@{RAG_MAX_CONTEXT}"), ("hy", "hybrid")):
            md.append(f"| {ten} | {t['n']} | {nhan} | {t[f'hit_{cfg}']}/{t['n']} | {t[f'full_{cfg}']}/{t['n']} "
                      f"| {t[f'recall_{cfg}']:.2f} | {t[f'prec_{cfg}']:.2f} |")
    md.append("")
    md.append(f"**Graph rescued (hybrid full, vector@{RAG_MAX_CONTEXT} KHÔNG full): {len(rescued)}**")
    for r in rescued:
        md.append(f"- {r['id']}: đường đi graph {r['duong_di_graph']} · hybrid={r['hy']}")
    md.append(f"\n**Graph hurt (vector@{RAG_MAX_CONTEXT} full, hybrid KHÔNG): {len(hurt)}**")
    for r in hurt:
        md.append(f"- {r['id']}: vN={r['vN']} · hybrid={r['hy']}")
    md.append(f"\n**Too easy (nhóm A mà vector@3 đã full — KHÔNG tính làm bằng chứng cho graph): {len(too_easy)}**")
    for r in too_easy:
        md.append(f"- {r['id']}: v3={r['v3']}")
    md.append("\n## Nhóm A chưa đạt full recall ở hybrid — chẩn đoán\n")
    chan = [r for r in ket_qua if r["nhom"] == "A" and not r["flags"]["hy"]["full"]]
    if not chan:
        md.append("(không có)")
    for r in chan:
        md.append(f"- {r['id']}: v3={r['v3']} · hybrid={r['hy']} · limit2={r['limit2']} · {r['chan_doan']}")
    md.append("\n## Câu nhóm A đủ điều kiện làm bằng chứng (không too_easy)\n")
    bang_chung = [r for r in ket_qua if r["nhom"] == "A" and not r["too_easy"]]
    for r in bang_chung:
        md.append(f"- {r['id']}: v3_full={r['flags']['v3']['full']} vN_full={r['flags']['vN']['full']} hy_full={r['flags']['hy']['full']}")
    (out_dir / "ket_qua_tong_hop.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"\nGraph rescued = {len(rescued)} · Graph hurt = {len(hurt)} · Too easy = {len(too_easy)}")
    print(f"Chi tiết: {out_dir/'ket_qua_chi_tiet.csv'} · Tổng hợp: {out_dir/'ket_qua_tong_hop.md'}")


if __name__ == "__main__":
    main()
