"""Văn bản luật thô (.txt) → file JSON luật đúng định dạng data/laws/*.json (task V6).

Cách dùng (đứng ở thư mục backend/, venv đã activate):
    python ../data/scripts/chunk_to_json.py <van_ban.txt> --out ../data/laws/labor_code_2019.json \
        --title "Bộ luật Lao động 2019" --law-type labor --version 45/2019/QH14 \
        --effective-date 2021-01-01 --source "<url nguồn>" --expect-count 220

    # Bản trích (chỉ lấy một khoảng Điều):
    python ../data/scripts/chunk_to_json.py blds.txt --out ../data/laws/civil_code_2015.json \
        --title "Bộ luật Dân sự 2015" --law-type civil --version 91/2015/QH13 --tu-dieu 472 --den-dieu 482

Có LỖI (0 Điều, content rỗng, trùng số, số Điều giảm, sai tổng) → in lỗi, thoát mã 1, KHÔNG ghi file.
Có CẢNH BÁO → vẫn ghi file nhưng in ra để soát tay. Sau đó nạp bằng load_laws.py như thường lệ.
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.rag.chunker import chunk_law_text  # noqa: E402
from app.rag.law_json import kiem_tra_chunks, loc_khoang_dieu, tao_json_luat  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="Văn bản luật thô → JSON luật")
    p.add_argument("van_ban", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--law-type", required=True, choices=["labor", "civil", "housing"])
    p.add_argument("--version", required=True)
    p.add_argument("--effective-date")
    p.add_argument("--source")
    p.add_argument("--expect-count", type=int, help="tổng số Điều kỳ vọng (sau khi lọc khoảng)")
    p.add_argument("--tu-dieu", type=int)
    p.add_argument("--den-dieu", type=int)
    a = p.parse_args()

    chunks = chunk_law_text(a.van_ban.read_text(encoding="utf-8"))
    chunks = loc_khoang_dieu(chunks, a.tu_dieu, a.den_dieu)
    loi, canh_bao = kiem_tra_chunks(chunks, a.expect_count)

    print(f"Tách được {len(chunks)} Điều" + (f" ({chunks[0]['article_number']} → {chunks[-1]['article_number']})" if chunks else ""))
    for c in canh_bao:
        print("  [CẢNH BÁO]", c)
    for e in loi:
        print("  [LỖI]", e)
    if loi:
        print("Có lỗi → KHÔNG ghi file. Sửa văn bản đầu vào rồi chạy lại.")
        return 1

    du_lieu = tao_json_luat(chunks, title=a.title, law_type=a.law_type, version=a.version,
                            effective_date=a.effective_date, source=a.source)
    a.out.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Đã ghi {a.out} — nạp bằng: python ../data/scripts/load_laws.py {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
