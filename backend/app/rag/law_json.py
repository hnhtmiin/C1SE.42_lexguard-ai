"""Kiểm tra kết quả chunker và dựng file JSON luật (task V6) — dùng bởi data/scripts/chunk_to_json.py.

Tách khỏi script để test được không cần file thật. Hàm thuần, không đụng database.
"""
import re

_DONG_NGHI_DINH_DINH = re.compile(r"^(?:Phần thứ|Mục \d|Chương [IVXLC]|Tiểu mục)", re.MULTILINE | re.IGNORECASE)
_CHAN_VAN_BAN = re.compile(r"được Quốc hội.*thông qua", re.IGNORECASE)


def kiem_tra_chunks(chunks: list[dict], expect_count: int | None = None) -> tuple[list[str], list[str]]:
    """Trả về (lỗi, cảnh báo). Có lỗi → KHÔNG được ghi file JSON.

    Lỗi: 0 chunk, content/title rỗng, article_number trùng, số Điều giảm (dấu hiệu Điều giả do ngắt dòng
    hoặc mục lục), tổng số Điều ≠ expect_count.
    Cảnh báo: số Điều nhảy cóc, content còn dòng giống tiêu đề Phần/Mục/Chương hoặc chân văn bản.
    """
    loi: list[str] = []
    canh_bao: list[str] = []
    if not chunks:
        return ["Không tách được Điều nào — kiểm tra văn bản đầu vào (có dòng 'Điều N.' ở đầu dòng không?)"], []

    da_thay: set[str] = set()
    so_truoc = None
    for c in chunks:
        ten = c["article_number"]
        if not c["content"].strip():
            loi.append(f"{ten}: content rỗng (mục lục ở đầu file? dòng 'Điều' bị ngắt?)")
        if not c["title"].strip():
            loi.append(f"{ten}: thiếu tiêu đề")
        if ten in da_thay:
            loi.append(f"{ten}: trùng số Điều")
        da_thay.add(ten)
        if so_truoc is not None:
            if c["article_no"] < so_truoc:
                loi.append(f"{ten}: số Điều giảm (trước đó Điều {so_truoc}) — Điều giả hoặc thứ tự sai")
            elif c["article_no"] > so_truoc + 1:
                canh_bao.append(f"{ten}: nhảy từ Điều {so_truoc} (thiếu {c['article_no'] - so_truoc - 1} Điều — bản trích thì bỏ qua)")
        so_truoc = c["article_no"]
        if _DONG_NGHI_DINH_DINH.search(c["content"]):
            canh_bao.append(f"{ten}: content có dòng giống tiêu đề Phần/Mục/Chương — kiểm tra lại")
        if _CHAN_VAN_BAN.search(c["content"]):
            canh_bao.append(f"{ten}: content có câu giống chân văn bản ('được Quốc hội … thông qua')")
        if not c["chapter"]:
            canh_bao.append(f"{ten}: chưa có chapter (văn bản thiếu dòng 'Chương …' phía trên?)")

    if expect_count is not None and len(chunks) != expect_count:
        loi.append(f"Tách được {len(chunks)} Điều, kỳ vọng {expect_count}")
    return loi, canh_bao


def loc_khoang_dieu(chunks: list[dict], tu: int | None = None, den: int | None = None) -> list[dict]:
    """Chỉ giữ Điều trong khoảng [tu, den] — dùng cho bản trích (vd BLDS chỉ lấy Điều 472–482)."""
    return [c for c in chunks if (tu is None or c["article_no"] >= tu) and (den is None or c["article_no"] <= den)]


def tao_json_luat(chunks: list[dict], *, title: str, law_type: str, version: str,
                  effective_date: str | None, source: str | None) -> dict:
    """Đúng định dạng data/laws/*.json mà load_laws.py đọc."""
    if law_type not in ("labor", "civil", "housing"):
        raise ValueError("law_type phải là 'labor', 'civil' hoặc 'housing'")
    return {
        "title": title, "law_type": law_type, "version": version,
        "effective_date": effective_date, "source": source,
        "articles": [
            {k: c[k] for k in ("chapter", "article_number", "article_no", "title", "content")} for c in chunks
        ],
    }
