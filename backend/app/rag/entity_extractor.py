"""Trích xuất thực thể và quan hệ bằng regex (rule-based): bắt mẫu 'Điều N' trong nội dung để phát hiện dẫn chiếu. KHÔNG dùng LLM."""
import re

PATTERN_DIEU = re.compile(r"\bĐiều\s+(\d+)\b", re.IGNORECASE)

def extract_entities(content: str, article_number: int) -> list:
    so_tim_duoc = [int(s) for s in PATTERN_DIEU.findall(content)]
    return [n for n in dict.fromkeys(so_tim_duoc) if n != article_number]