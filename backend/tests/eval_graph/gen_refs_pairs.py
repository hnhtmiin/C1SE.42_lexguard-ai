"""Bước 1 của eval graph: liệt kê toàn bộ cạnh REFERENCES từ data/laws/*.json.

Dùng ĐÚNG logic production: app.rag.entity_extractor.extract_entities + đối chiếu
"điều đích phải tồn tại trong cùng bộ luật" (graph_builder.py:124-150 tra map từ
PostgreSQL; ở đây tra tập số điều trong chính file JSON — cùng một nguồn dữ liệu).

Chạy từ thư mục backend/:
    .venv/bin/python tests/eval_graph/gen_refs_pairs.py
Ghi ra: tests/eval_graph/refs_pairs.json
"""
import json
import re
import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[2]
_REPO = _BACKEND.parent
sys.path.insert(0, str(_BACKEND))

from app.rag.entity_extractor import extract_entities  # noqa: E402

LUAT_FILES = [_REPO / "data" / "laws" / f for f in ("labor_code_2019.json", "civil_code_2015.json")]
OUT = Path(__file__).resolve().parent / "refs_pairs.json"


def lay_cac_cap() -> list[dict]:
    pairs = []
    for f in LUAT_FILES:
        d = json.load(open(f, encoding="utf-8"))
        ten_luat, law_type = d["title"], d["law_type"]
        so_dieu = {int(re.search(r"\d+", a["article_number"]).group(0)) for a in d["articles"]}
        for a in d["articles"]:
            n = int(re.search(r"\d+", a["article_number"]).group(0))
            for b in extract_entities(a["content"], n, ten_luat):
                if b in so_dieu:  # chống node ma, giống graph_builder
                    pairs.append({"luat": law_type, "tu_dieu": n, "den_dieu": b})
    return pairs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pairs = lay_cac_cap()
    pairs.sort(key=lambda p: (p["luat"], p["tu_dieu"], p["den_dieu"]))
    OUT.write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding="utf-8")
    labor = sum(1 for p in pairs if p["luat"] == "labor")
    civil = sum(1 for p in pairs if p["luat"] == "civil")
    print(f"Tổng cạnh: {len(pairs)} (labor {labor}, civil {civil}) -> {OUT}")
