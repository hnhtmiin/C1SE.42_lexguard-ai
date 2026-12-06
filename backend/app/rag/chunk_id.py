"""Mã định danh TẤT ĐỊNH cho bộ luật và Điều luật (task C1, sửa lỗi L1).

Trước đây legal_chunks.id do PostgreSQL sinh ngẫu nhiên và load_laws.py xoá-rồi-tạo-lại mỗi lần nạp →
mỗi lần nạp lại luật, chunk_id đổi hết → Neo4j giữ node cũ, FAISS phải tính lại toàn bộ, nhãn đánh giá
trỏ vào mã chết. Giờ mã được TÍNH RA từ (số hiệu luật, số Điều): cùng một Điều luôn cùng một mã, ở mọi
máy, mọi lần nạp.

Hàm ở đây là hàm thuần (không đụng database) để test được không cần Docker.
"""
import re
import unicodedata
import uuid
import hashlib

# Hằng số cố định của dự án — KHÔNG ĐƯỢC ĐỔI: đổi là toàn bộ chunk_id đổi theo.
NAMESPACE_LEXGUARD = uuid.UUID("6f1c2a9e-4b7d-4e3a-9c55-1a2b3c4d5e6f")


def _chuan_hoa(s: str) -> str:
    """NFC + gộp khoảng trắng — để "Điều  25" hay "Điều 25" (dạng Unicode tổ hợp) ra cùng một mã."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def ma_van_ban(version: str) -> uuid.UUID:
    """legal_documents.id của một bộ luật, vd version '45/2019/QH14'."""
    return uuid.uuid5(NAMESPACE_LEXGUARD, _chuan_hoa(version))


def ma_dieu(version: str, article_number: str) -> uuid.UUID:
    """legal_chunks.id (= chunk_id) của một Điều, vd ('45/2019/QH14', 'Điều 25')."""
    return uuid.uuid5(NAMESPACE_LEXGUARD, f"{_chuan_hoa(version)}|{_chuan_hoa(article_number)}")


def ma_dieu_revision(
    version: str,
    article_number: str,
    content: str,
) -> uuid.UUID:
    """Generate a stable ID for a revised article content."""
    content_hash = hashlib.sha256(
        unicodedata.normalize("NFC", content).encode("utf-8")
    ).hexdigest()

    revision_key = (
        f"{_chuan_hoa(version)}|"
        f"{_chuan_hoa(article_number)}|"
        f"{content_hash}"
    )

    return uuid.uuid5(NAMESPACE_LEXGUARD, revision_key)


def phan_loai_thay_doi(
    hien_co: dict[str, tuple], moi: dict[str, tuple]
) -> tuple[list[str], list[str], list[str], list[str]]:
    """So dữ liệu đang có trong DB với dữ liệu mới từ JSON (khoá = chunk_id, giá trị = các cột nội dung).

    Trả về 4 danh sách chunk_id: (thêm, cập nhật, không đổi, xoá).
    """
    them = [k for k in moi if k not in hien_co]
    cap_nhat = [k for k in moi if k in hien_co and hien_co[k] != moi[k]]
    khong_doi = [k for k in moi if k in hien_co and hien_co[k] == moi[k]]
    xoa = [k for k in hien_co if k not in moi]
    return them, cap_nhat, khong_doi, xoa
