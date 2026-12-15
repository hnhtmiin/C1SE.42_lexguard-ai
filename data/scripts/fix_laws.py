"""Làm sạch + bổ sung metadata cho data/laws/*.json (Phase 2).

Chạy:  backend/.venv/bin/python data/scripts/fix_laws.py [--check]
  --check : chỉ in thống kê, KHÔNG ghi file.
Nội dung luật KHÔNG bị viết lại: chỉ chuẩn hoá khoảng trắng/Unicode, tách phụ lục
(nguồn: data/raw/_luu_tru_*.txt và bảng lương từ docx nguồn), thêm metadata.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAWS = ROOT / "data" / "laws"
RAW = ROOT / "data" / "raw"
TOKEN_THRESHOLD = 1200  # giả định: điều dài hơn 1200 token thì tách theo khoản

FILES = ["labor_code_2019.json", "nghi_dinh_145_2020.json", "nghi_dinh_293_2025.json"]
STATS: dict[str, int] = {}


def bump(name: str, n: int = 1) -> None:
    STATS[name] = STATS.get(name, 0) + n


def clean_text(text: str) -> str:
    """NFC + NBSP→space + tab sau số khoản → space."""
    out = unicodedata.normalize("NFC", text)
    if "\u00a0" in out:
        bump("NBSP→space")
        out = out.replace("\u00a0", " ")
    if "\t" in out:
        bump("tab→space")
        out = out.replace("\t", " ")
    return out


def article_no_of(article_number: str) -> int | None:
    m = re.match(r"^Điều\s+(\d+)(?:\.\d+)?$", article_number)
    return int(m.group(1)) if m and "." not in article_number else None


def load_nd293_table() -> str:
    """Bảng lương Điều 3 NĐ293, đọc từ dump docx dạng [kind, payload]."""
    path = Path("/tmp/opencode/nd293_body.json")
    if not path.exists():
        return ""
    blocks = json.loads(path.read_text(encoding="utf-8"))
    for kind, payload in blocks:
        if kind == "tbl" and any("5.310.000" in row for row in payload):
            return "\n".join(row.replace("\n", " ") for row in payload)
    return ""


def restore_wage_table(doc: dict) -> None:
    """Chèn bảng lương vào Điều 3 ngay sau 'theo vùng như sau:' (nguyên văn nguồn)."""
    table = load_nd293_table()
    if not table:
        return
    for a in doc["articles"]:
        if a["article_number"] != "Điều 3":
            continue
        if "5.310.000" in a["content"]:
            return
        m = re.search(r"(theo vùng như sau:)\s*\n", a["content"])
        if not m:
            return
        a["content"] = a["content"][: m.end()] + table + "\n" + a["content"][m.end():]
        bump("NĐ293 Đ3 khôi phục bảng lương")
        return


def split_nd145_appendix(doc: dict) -> None:
    """Tách Phụ lục I-III khỏi Điều 115 (nguồn: file lưu trữ trong data/raw)."""
    src = RAW / "_luu_tru_nd145_phu_luc.txt"
    for a in doc["articles"]:
        if a["article_number"] != "Điều 115":
            continue
        i = a["content"].find("Phụ lục I (Kèm theo")
        if i >= 0:
            a["content"] = a["content"][:i].rstrip()
            bump("NĐ145 tách phụ lục khỏi Đ115")
        break
    text = clean_text(src.read_text(encoding="utf-8")) if src.exists() else ""
    if not text:
        return
    parts = [p.strip() for p in re.split(r"(?=Phụ lục (?:I|II|III)\b)", text) if p.strip()]
    doc["appendices"] = []
    for p in parts:
        num = re.match(r"Phụ lục (I{1,3})", p)
        if not num:
            continue
        doc["appendices"].append(
            {
                "appendix_number": f"Phụ lục {num.group(1)}",
                "title": "Mẫu biểu kèm theo Nghị định 145/2020/NĐ-CP",
                "content": p,
            }
        )
    bump("NĐ145 phụ lục I-III", len(doc["appendices"]))


def split_nd293_appendix(doc: dict) -> None:
    """Tách Danh mục địa bàn khỏi Điều 5, chia 4 vùng (nguồn: file lưu trữ)."""
    src = RAW / "_luu_tru_nd293_phu_luc.txt"
    for a in doc["articles"]:
        if a["article_number"] != "Điều 5":
            continue
        m = re.search(r"Phụ lục\s+DANH MỤC ĐỊA BÀN", a["content"])
        if m:
            a["content"] = a["content"][: m.start()].rstrip()
            bump("NĐ293 tách phụ lục khỏi Đ5")
        text = clean_text(src.read_text(encoding="utf-8")) if src.exists() else ""
        if not text:
            return
        province = ""
        regions: dict[str, list[str]] = {"I": [], "II": [], "III": [], "IV": []}
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if re.match(r"^\d+\.\s+(Tỉnh|Thành phố)\s+.+\s+-\s+Vùng", line):
                province = line
            marks = list(re.finditer(r"-\s+Vùng\s+(I{1,3}|IV),?\s+gồm", line))
            for idx, rm in enumerate(marks):
                key = rm.group(1)
                if key not in regions:
                    continue
                end = marks[idx + 1].start() if idx + 1 < len(marks) else len(line)
                seg = line[rm.start():end].strip()
                regions[key].append(f"{province}: {seg}" if province else seg)
        doc["appendices"] = []
        for key in ("I", "II", "III", "IV"):
            if regions[key]:
                doc["appendices"].append(
                    {
                        "appendix_number": f"Địa bàn vùng {key}",
                        "title": "Danh mục địa bàn áp dụng mức lương tối thiểu từ 01/01/2026",
                        "content": "\n".join(regions[key]),
                    }
                )
        bump("NĐ293 phụ lục theo vùng", len(doc["appendices"]))
        return


_tokenizer = None


def tokens(text: str) -> int:
    global _tokenizer
    if _tokenizer is None:
        try:
            from transformers import AutoTokenizer

            _tokenizer = AutoTokenizer.from_pretrained(
                "Qwen/Qwen3-Embedding-0.6B", local_files_only=True
            )
        except Exception:
            _tokenizer = False
    if _tokenizer is False:
        return len(text) // 4
    return len(_tokenizer.encode(text))


def split_long_articles(doc: dict) -> None:
    """Điều > TOKEN_THRESHOLD: tách theo khoản, giữ liên kết parent_article."""
    out = []
    for a in doc["articles"]:
        if not a.get("is_substantive", True) or "." in a["article_number"]:
            out.append(a)
            continue
        content = a["content"]
        if tokens(content) <= TOKEN_THRESHOLD or not re.search(r"(?m)^1\.\s", content):
            out.append(a)
            continue
        pieces = re.split(r"(?m)^(?=\d+\.\s)", content)
        intro, khoan = pieces[0].strip(), [p.strip() for p in pieces[1:] if p.strip()]
        if len(khoan) < 2:
            out.append(a)
            continue
        if intro:
            parent = dict(a)
            parent["content"] = intro
            parent["is_substantive"] = False
            out.append(parent)
        so = a["article_number"].replace("Điều ", "")
        for i, p in enumerate(khoan, 1):
            child = dict(a)
            child["article_number"] = f"Điều {so}.{i}"
            child["article_no"] = None
            child["parent_article"] = a["article_number"]
            child["content"] = p
            child["is_substantive"] = True
            out.append(child)
        bump(f"tách điều quá dài ({a['article_number']})")
    rong = [x for x in out if not x["content"].strip()]
    if rong:
        bump("bỏ điều rỗng", len(rong))
    doc["articles"] = [x for x in out if x["content"].strip()]


def fix_document(path: Path, check: bool) -> None:
    doc = json.loads(path.read_text(encoding="utf-8"))
    name = path.name
    doc["source_url"] = (
        doc.get("source") if str(doc.get("source", "")).startswith("http")
        else "https://vanban.chinhphu.vn"
    )
    if name == "nghi_dinh_293_2025.json":
        restore_wage_table(doc)
        split_nd293_appendix(doc)
    if name == "nghi_dinh_145_2020.json":
        split_nd145_appendix(doc)

    for a in doc["articles"]:
        a["content"] = clean_text(a["content"])
        a["article_no"] = article_no_of(a["article_number"])
        if name == "labor_code_2019.json" and a["article_number"] in ("Điều 219", "Điều 220"):
            a["is_substantive"] = False
            bump("BLLĐ Đ219/220 is_substantive=false")

    split_long_articles(doc)

    so_dieu = sum(1 for a in doc["articles"] if "." not in a["article_number"].replace("Điều ", ""))
    max_tok = max(tokens(a["content"]) for a in doc["articles"])
    over = {a["article_number"]: tokens(a["content"]) for a in doc["articles"] if tokens(a["content"]) > TOKEN_THRESHOLD}
    print(f"{name}: {len(doc['articles'])} điều (base {so_dieu}) | max {max_tok} token | over {over or '{}'} | appendices {len(doc.get('appendices', []))}")
    if not check:
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name in FILES:
        fix_document(LAWS / name, args.check)
    print("\nThống kê sửa lỗi:")
    for k in sorted(STATS):
        print(f"  {k}: {STATS[k]}")
    print("Mode:", "CHECK (không ghi)" if args.check else "ĐÃ GHI")


if __name__ == "__main__":
    main()