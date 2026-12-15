"""Kiểm tra cấu trúc data/laws/*.json (Phase 1).

Chạy từ repo root:  python data/scripts/validate_laws.py [file.json ...] [--expect-count N]
Không sửa dữ liệu — chỉ báo lỗi/cảnh báo; exit 1 nếu có lỗi.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

LAWS_DIR = Path(__file__).resolve().parents[1] / "laws"
HEADERS = ("title", "law_type", "version", "effective_date", "source")
LAW_TYPES = {"labor", "civil", "housing"}
ART_RE = re.compile(r"^Điều\s+(\d+)(?:\.\d+)?$")


def validate(path: Path, expect_count=None):
    """Trả (errors, warnings) cho một file JSON luật."""
    errs, warns = [], []
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in HEADERS:
        if not data.get(key):
            errs.append(f"thiếu header '{key}'")
    if data.get("law_type") not in LAW_TYPES:
        errs.append(f"law_type không hợp lệ: {data.get('law_type')!r}")

    articles = data.get("articles")
    if not isinstance(articles, list) or not articles:
        errs.append("articles rỗng hoặc không phải list")
        return errs, warns

    seen, nums = set(), []
    for i, art in enumerate(articles):
        if not isinstance(art, dict):
            errs.append(f"article[{i}] không phải dict")
            continue
        number = art.get("article_number")
        match = ART_RE.match(number or "")
        if not match:
            errs.append(f"article[{i}] article_number sai định dạng: {number!r}")
        else:
            nums.append(int(match.group(1)))
        if number in seen:
            errs.append(f"trùng article_number: {number}")
        seen.add(number)

        content = art.get("content")
        if not isinstance(content, str) or not content.strip():
            errs.append(f"{number}: content rỗng")
        else:
            if "\t" in content or "\u00a0" in content:
                warns.append(f"{number}: còn tab/NBSP (Phase 2 sẽ dọn)")
            if content != unicodedata.normalize("NFC", content):
                warns.append(f"{number}: content chưa chuẩn NFC")
        if art.get("article_no") is not None:
            if not isinstance(art["article_no"], int) or (
                match and art["article_no"] != int(match.group(1))
            ):
                errs.append(f"{number}: article_no không khớp số điều")
        if not isinstance(art.get("is_substantive", True), bool):
            errs.append(f"{number}: is_substantive phải là bool")
        if art.get("parent_article") is not None and not isinstance(art["parent_article"], str):
            errs.append(f"{number}: parent_article phải là str")

    if nums:
        missing = sorted(set(range(min(nums), max(nums) + 1)) - set(nums))
        if missing:
            warns.append(f"số điều không liên tục, thiếu: {missing}")
    if expect_count is not None and len(articles) != expect_count:
        errs.append(f"số điều {len(articles)} != --expect-count {expect_count}")
    return errs, warns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--expect-count", type=int, default=None)
    args = parser.parse_args()

    files = args.files or sorted(LAWS_DIR.glob("*.json"))
    failed = 0
    for path in files:
        errs, warns = validate(path, args.expect_count)
        status = "LỖI" if errs else "OK"
        print(f"[{status}] {path.name}: {len(errs)} lỗi, {len(warns)} cảnh báo")
        for e in errs:
            print(f"   ERR  {e}")
        for w in warns:
            print(f"   WARN {w}")
        failed += bool(errs)
    print(f"Tổng: {len(files)} file, {failed} file lỗi")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
