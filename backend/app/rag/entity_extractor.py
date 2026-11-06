"""Trích xuất thực thể bằng regex (rule-based, KHÔNG dùng LLM): từ nội dung một Điều, lấy ra các số Điều mà nó dẫn chiếu tới."""
import re
import unicodedata

# "Điều 24", hoặc cả danh sách "Điều 24, 25 và 26" (các số nối bằng "," hoặc "và")
PATTERN_DIEU = re.compile(r"\bĐiều\s+(\d+)((?:\s*(?:,|và)\s*\d+)*)", re.IGNORECASE)
PATTERN_SO = re.compile(r"\d+")

# "của Bộ luật/Luật <tên>" — tên cắt ở dấu câu để không lẫn phần sau
PATTERN_LUAT_KHAC = re.compile(r"^\s*của\s+(?:Bộ\s+luật|Luật)\s+([^,.;:\n]{1,60})", re.IGNORECASE)

# Từ chung, không dùng để nhận diện luật nào
_TU_CHUNG = {"bộ", "luật", "và", "của", "này", "năm"}


def _tu_dac_trung(ten: str) -> set[str]:
    """Bỏ từ chung và số ra khỏi tên luật, còn lại là các từ nhận diện."""
    ten = unicodedata.normalize("NFC", ten).lower()
    return {w for w in ten.split() if w not in _TU_CHUNG and not w.isdigit()}


def _cung_luat(ten_trong_van_ban: str, ten_luat: str) -> bool:
    """Tên luật trong văn bản có phải luật đang xét không (vd 'Lao động' với 'Bộ luật Lao động 2019')."""
    if ten_trong_van_ban.strip().lower().startswith("này"):
        return True
    if not ten_luat:
        return False
    return bool(_tu_dac_trung(ten_trong_van_ban) & _tu_dac_trung(ten_luat))


def extract_entities(content: str, article_number: int, ten_luat: str = "") -> list:
    """Trả về danh sách số Điều được `content` dẫn chiếu (bỏ tự trỏ, bỏ trùng, giữ thứ tự).

    `ten_luat`: tên luật đang xét (vd "Bộ luật Lao động 2019"), dùng để phân biệt
    "của Bộ luật này" / "của Bộ luật Lao động" với dẫn chiếu sang luật khác.
    """
    ket_qua: list[int] = []
    for m in PATTERN_DIEU.finditer(content):
        # Chỉ xét đoạn tới trước "Điều" kế tiếp — tránh bắt nhầm phần "của ..." thuộc Điều sau
        duoi = content[m.end(): m.end() + 60]
        cat = re.search(r"\bĐiều\b", duoi, re.IGNORECASE)
        if cat:
            duoi = duoi[:cat.start()]
        luat = PATTERN_LUAT_KHAC.match(duoi)
        if luat and not _cung_luat(luat.group(1), ten_luat):
            continue  # dẫn chiếu sang luật khác → không nối trong đồ thị của luật này
        for s in PATTERN_SO.findall(m.group(0)):
            n = int(s)
            if n != article_number and n not in ket_qua:
                ket_qua.append(n)
    return ket_qua
