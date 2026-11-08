"""Hàm chấm điểm cho bộ đánh giá truy xuất (task V7) — hàm thuần, test được không cần model/DB.

Định dạng nhãn (data/evaluation/labels/*.json), mỗi phần tử:
    {"query": "...", "contract_type": "labor" | "lease",
     "expected": [{"law_type": "labor", "article_number": "Điều 25"}]}      # [] = KHÔNG có Điều phù hợp trong kho
Định dạng cũ của rag_queries_week1.json ({"query", "expected_article"}) vẫn đọc được (xem chuan_hoa_nhan).
So khớp theo CẶP (loại luật, số Điều) — không theo số Điều đơn thuần, vì "Điều 25" có ở cả 2 bộ luật (lỗi L8).
"""
from app.rag.config import CONTRACT_TYPE_TO_LAW_TYPES


def chuan_hoa_nhan(item: dict, contract_type_mac_dinh: str = "labor") -> dict:
    """Đưa nhãn (định dạng mới hoặc cũ) về {query, contract_type, expected: set[(law_type, article)]}."""
    ct = item.get("contract_type", contract_type_mac_dinh)
    if "expected" in item:
        expected = {(e["law_type"], e["article_number"]) for e in item["expected"]}
    else:  # định dạng cũ: chỉ có expected_article, luật suy ra từ loại hợp đồng
        law_type = CONTRACT_TYPE_TO_LAW_TYPES[ct][0]
        expected = {(law_type, item["expected_article"])} if item.get("expected_article") else set()
    return {"query": item["query"], "contract_type": ct, "expected": expected}


def hang_trung(ket_qua: list[tuple[str, str]], expected: set[tuple[str, str]]) -> int | None:
    """Vị trí (1-based) của Điều đúng đầu tiên trong danh sách kết quả [(law_type, article)], không có → None."""
    for i, cap in enumerate(ket_qua, 1):
        if cap in expected:
            return i
    return None


def chon_nguong(diem_trong_kho: list[float], diem_ngoai_kho: list[float]) -> dict:
    """Chọn ngưỡng điểm top-1 để tách câu CÓ Điều phù hợp trong kho với câu KHÔNG có.

    Thử mọi điểm làm ngưỡng; chọn ngưỡng có tỉ lệ phân loại đúng cao nhất; hoà thì chọn ngưỡng THẤP hơn
    (ưu tiên không bỏ sót câu có căn cứ — bỏ sót nguy hiểm hơn gọi LLM thừa).
    """
    tong = len(diem_trong_kho) + len(diem_ngoai_kho)
    if not tong:
        return {"nguong": 0.0, "giu_trong_kho": 0, "chan_ngoai_kho": 0, "ti_le_dung": 0.0}
    tot = None
    for t in sorted({0.0, *diem_trong_kho, *diem_ngoai_kho}):
        giu = sum(s >= t for s in diem_trong_kho)
        chan = sum(s < t for s in diem_ngoai_kho)
        ti_le = (giu + chan) / tong
        if tot is None or ti_le > tot["ti_le_dung"]:
            tot = {"nguong": round(t, 4), "giu_trong_kho": giu, "chan_ngoai_kho": chan, "ti_le_dung": round(ti_le, 4)}
    return tot
