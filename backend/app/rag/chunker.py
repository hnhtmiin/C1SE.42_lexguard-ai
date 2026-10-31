"""Cắt văn bản luật thành từng Điều, giữ metadata chương/điều. Đầu vào: văn bản luật thô. Đầu ra: danh sách chunk để lưu vào PostgreSQL.

Task V6 — đã sửa các lỗi tái hiện được (LOG-TUAN-2-VECTOR.md mục 3):
  - Unicode dạng tổ hợp (NFD, hay gặp khi copy PDF) → trước cho 0 chunk         → chuẩn hoá NFC
  - Dòng thụt đầu dòng / bắt đầu bằng NBSP → trước cho 0 chunk                 → chuẩn hoá từng dòng
  - "Phần thứ…", "Mục 3" (không dấu chấm), "Mục 3:", "Tiểu mục" dính vào Điều trước → bỏ qua như "Mục N."
  - Chân văn bản ("Bộ luật này được Quốc hội … thông qua…", chữ ký) dính vào Điều cuối → cắt bỏ
  - "CHƯƠNG III" viết hoa → trước mất chapter                                   → không phân biệt hoa thường
  - "Điều 3: Tiêu đề" → trước title = ": Tiêu đề"                                → nhận cả "." và ":"
  - "Điều 2a" (Điều bổ sung) → trước thành Điều 2 trùng số                         → giữ "Điều 2a"
  - Dòng bị ngắt cứng làm "Điều 400 của Bộ luật này" đứng đầu dòng → trước tạo Điều giả
                                                                                  → chữ sau số Điều viết thường = câu bị ngắt, không phải tiêu đề Điều
  - Nhánh "tiêu đề ở dòng riêng" trước gần như mã chết (\\s* nuốt xuống dòng)     → regex chỉ ăn khoảng trắng cùng dòng
  - chapter chuẩn hoá về "Chương <số La Mã>" (khớp JSON hiện có + Chapter.number của Neo4j)
"""
import re
import unicodedata

# Chỉ khớp khi các từ khoá này nằm NGAY ĐẦU DÒNG (re.MULTILINE + ^) — cách chặn bẫy "Điều 24" xuất hiện
# giữa câu (vd "...theo quy định tại Điều 24...") bị hiểu nhầm thành một Điều mới.
# [ \t]* thay cho \s* để KHÔNG nuốt qua dấu xuống dòng.
_CHUONG_RE = re.compile(r"^Chương[ \t]+([IVXLC]+)\b.*$", re.MULTILINE | re.IGNORECASE)
# Hậu tố "a" của "Điều 2a" chỉ nhận khi KHÔNG có chữ cái theo sau — tránh "Điều 25Thời gian" (OCR dính
# chữ) bị đọc thành "Điều 25t" + "hời gian" rồi bị bỏ nhầm như dòng ngắt.
_DIEU_RE = re.compile(r"^Điều[ \t]+(\d+)([a-zđ](?![^\W\d_]))?[ \t]*[.:]?[ \t]*(.*)$", re.MULTILINE | re.IGNORECASE)
# Tiêu đề phân cấp KHÔNG thuộc nội dung Điều nào — bỏ qua cả dòng đó lẫn dòng tên (viết hoa) ngay dưới.
# Bắt buộc có số/số La Mã sau "Mục": dòng nội dung "Mục đích thuê là…" KHÔNG phải tiêu đề.
_TIEU_DE_KHAC_RE = re.compile(
    r"^(?:Phần[ \t]+thứ[ \t]+\S+|(?:Tiểu[ \t]+)?mục[ \t]+(?:\d+|[IVXLC]+)\b).*$", re.MULTILINE | re.IGNORECASE
)
# Chân văn bản: từ dòng này trở đi không còn là nội dung luật.
_CHAN_VAN_BAN_RE = re.compile(
    r"^(?:(?:Bộ[ \t]+)?luật[ \t]+này[ \t]+(?:đã[ \t]+)?được[ \t]+Quốc[ \t]+hội|Nơi[ \t]+nhận[ \t]*:)",
    re.MULTILINE | re.IGNORECASE,
)


def chuan_hoa_van_ban(raw_text: str) -> str:
    """NFC, đổi NBSP/tab thành dấu cách, bỏ khoảng trắng đầu/cuối từng dòng, gộp dấu cách liên tiếp."""
    s = unicodedata.normalize("NFC", raw_text).replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\xa0", " ").replace("\t", " ")
    return "\n".join(re.sub(r" {2,}", " ", line).strip() for line in s.split("\n"))


def _la_tieu_de_dieu(m: re.Match) -> bool:
    """'Điều 400 của Bộ luật này…' ở đầu dòng do bị ngắt cứng: chữ ngay sau số là chữ thường → không phải tiêu đề."""
    phan_sau = m.group(3)
    return not (phan_sau and phan_sau[0].islower())


def chunk_law_text(raw_text: str) -> list[dict]:
    """Tách văn bản luật thô thành danh sách chunk.

    Mỗi phần tử trả về: {chapter, article_number, article_no, title, content}.
    Hàm THUẦN: không đụng database, không đọc/ghi file — chỉ nhận chuỗi, trả list.
    """
    text = chuan_hoa_van_ban(raw_text)
    chan = _CHAN_VAN_BAN_RE.search(text)
    if chan:
        text = text[: chan.start()]

    # Gom các "cột mốc" (Chương / Điều / tiêu đề khác), sắp theo vị trí xuất hiện trong văn bản
    markers = []
    for m in _CHUONG_RE.finditer(text):
        markers.append((m.start(), m.end(), "chuong", m))
    for m in _DIEU_RE.finditer(text):
        if _la_tieu_de_dieu(m):
            markers.append((m.start(), m.end(), "dieu", m))
    for m in _TIEU_DE_KHAC_RE.finditer(text):
        markers.append((m.start(), m.end(), "khac", m))
    markers.sort(key=lambda x: x[0])

    chunks: list[dict] = []
    current_chapter = ""

    for i, (_, end, kind, m) in enumerate(markers):
        # "block" = đoạn văn bản từ SAU dòng cột mốc này tới TRƯỚC cột mốc tiếp theo
        next_start = markers[i + 1][0] if i + 1 < len(markers) else len(text)
        block = text[end:next_start]

        if kind == "chuong":
            current_chapter = f"Chương {m.group(1).upper()}"
            continue  # dòng tên chương (nếu có) nằm trong block này → bỏ cùng

        if kind == "khac":
            continue  # "Mục…", "Phần thứ…", "Tiểu mục…" + dòng tên bên dưới → không thuộc Điều nào

        # kind == "dieu"
        so, hau_to, tieu_de_cung_dong = m.group(1), (m.group(2) or "").lower(), m.group(3).strip()
        article_no = int(so)

        if tieu_de_cung_dong:
            # Trường hợp thường gặp: "Điều 25. Thời gian thử việc" nằm chung 1 dòng
            title = tieu_de_cung_dong
            content = block.strip()
        else:
            # Ca khó: số Điều một dòng riêng, tiêu đề nằm ở dòng kế tiếp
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
                "article_number": f"Điều {so}{hau_to}",
                "article_no": article_no,
                "title": title,
                "content": content,
            }
        )

    return chunks
