"""Chuyển .docx/.doc → .txt theo đúng thứ tự đoạn + bảng (task Phase 3).

Dùng:
    cd backend && python ../data/scripts/docx_to_text.py <nguon.docx> --out <dich.txt>

- Đoạn văn: in từng đoạn một dòng.
- Bảng: mỗi dòng bảng in thành " | " nối các ô (ô nhiều dòng → gộp space).
- KHÔNG sửa nội dung; chỉ nối lại đúng thứ tự tài liệu gốc.
"""
import argparse
import sys
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def iter_block_items(doc):
    from docx.oxml.ns import qn

    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    doc = Document(args.src)
    lines: list[str] = []
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if text:
                lines.append(text)
        else:
            for row in block.rows:
                cells = [" ".join(c.text.split()) for c in row.cells]
                lines.append(" | ".join(cells))

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Đã ghi {args.out}: {len(lines)} dòng")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
