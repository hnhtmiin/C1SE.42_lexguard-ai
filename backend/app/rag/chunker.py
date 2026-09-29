"""Cắt văn bản luật thành từng Điều, giữ metadata chương/điều. Đầu vào: văn bản luật thô. Đầu ra: danh sách chunk để lưu vào PostgreSQL."""
import re

# Chỉ khớp khi các từ khoá này nằm NGAY ĐẦU DÒNG (re.MULTILINE + ^).
# Đây là cách chặn bẫy "Điều 24" xuất hiện giữa câu (vd "...theo quy định tại Điều 24...")
# bị hiểu nhầm thành một Điều mới.
_CHUONG_RE = re.compile(r"^Chương\s+[IVXLC]+.*$", re.MULTILINE)
_DIEU_RE = re.compile(r"^Điều\s+(\d+)\.?\s*(.*)$", re.MULTILINE)
# Tiêu đề "Mục N. ..." (mục con trong chương) — không thuộc nội dung Điều nào, phải bỏ qua.
# Thêm dòng này để tránh đúng lỗi đã gặp: dán nhầm dòng "Mục 2. ..." vào cuối content
# của Điều đứng ngay trước nó.
_MUC_RE = re.compile(r"^Mục\s+\d+\..*$", re.MULTILINE)


def chunk_law_text(raw_text: str) -> list[dict]:
    """Tách văn bản luật thô thành danh sách chunk.

    Mỗi phần tử trả về: {chapter, article_number, article_no, title, content}.
    Hàm THUẦN: không đụng database, không đọc/ghi file — chỉ nhận chuỗi, trả list.
    """
    # Gom cả 3 loại "cột mốc" (Chương / Điều / Mục) lại, sắp theo vị trí xuất hiện trong văn bản
    markers = []
    for m in _CHUONG_RE.finditer(raw_text):
        markers.append((m.start(), m.end(), "chuong", m))
    for m in _DIEU_RE.finditer(raw_text):
        markers.append((m.start(), m.end(), "dieu", m))
    for m in _MUC_RE.finditer(raw_text):
        markers.append((m.start(), m.end(), "muc", m))
    markers.sort(key=lambda x: x[0])

    chunks: list[dict] = []
    current_chapter = ""

    for i, (_, end, kind, m) in enumerate(markers):
        # "block" = đoạn văn bản từ SAU dòng cột mốc này tới TRƯỚC cột mốc tiếp theo
        next_start = markers[i + 1][0] if i + 1 < len(markers) else len(raw_text)
        block = raw_text[end:next_start]

        if kind == "chuong":
            current_chapter = m.group(0).strip()
            continue

        if kind == "muc":
            # Tiêu đề mục con — cố tình không làm gì, để nó "biến mất" khỏi mọi content
            continue

        # kind == "dieu"
        article_no = int(m.group(1))
        title_same_line = m.group(2).strip()

        if title_same_line:
            # Trường hợp thường gặp: "Điều 25. Thời gian thử việc" nằm chung 1 dòng
            title = title_same_line
            content = block.strip()
        else:
            # Ca khó: số Điều một dòng riêng, tiêu đề nằm ở dòng kế tiếp
            # (vd "Điều 27" rồi xuống dòng mới "Kết thúc thời gian thử việc")
            lines = block.splitlines()
            title = ""
            content_start_line = 0
            for j, line in enumerate(lines):
                if line.strip():
                    title = line.strip()
                    content_start_line = j + 1
                    break
            content = "\n".join(lines[content_start_line:]).strip()

        chunks.append(
            {
                "chapter": current_chapter,
                "article_number": f"Điều {article_no}",
                "article_no": article_no,
                "title": title,
                "content": content,
            }
        )

    return chunks
