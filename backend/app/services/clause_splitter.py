"""Tách hợp đồng thành từng điều khoản: ưu tiên regex 'Điều N', LLM là phương án dự phòng (task G5).

Luồng: chuẩn hoá văn bản → cắt theo các dòng bắt đầu bằng "Điều N" → nếu văn bản dài mà regex chỉ ra
0/1 điều khoản (hợp đồng đánh số kiểu "1., 2." chẳng hạn) thì nhờ LLM theo Phụ lục A.3 và validate Pydantic.
Phần mở đầu (tên hai bên, căn cứ) bị bỏ vì nằm trước "Điều 1"; phần chữ ký ở cuối bị cắt khỏi điều cuối.
"""
import logging

import re

from pydantic import BaseModel, ConfigDict, ValidationError

from app.rag.chunker import chuan_hoa_van_ban
from app.schemas.llm import DieuKhoan

logger = logging.getLogger(__name__)

__all__ = ["tach_dieu_khoan"]

# Văn bản đủ dài mà regex vẫn không thấy cấu trúc → mới đáng gọi LLM (điều khoản lẻ thì đừng tốn tiền).
NGUONG_VAN_BAN_DAI = 400

# Dòng bắt đầu bằng "Điều <số>". Bỏ qua "Điều 25 của Bộ luật ..." (dẫn chiếu giữa câu, không phải tiêu đề).
_PATTERN_DIEU = re.compile(r"^Điều\s+(\d+)(?!\s*của\s)", re.IGNORECASE | re.MULTILINE)

# Dòng mở đầu khối chữ ký.
_CHU_KY_DAU = (
    "đại diện",
    "bên a",
    "bên b",
    "bên thuê",
    "bên cho thuê",
    "người lao động",
    "người sử dụng lao động",
    "ký tên",
    "chữ ký",
)
_DAI_TOI_DA_DONG_CHU_KY = 45  # dài hơn là câu văn trong điều khoản, không phải dòng chữ ký


class _KetQuaTachDieuKhoan(BaseModel):
    """Khuôn Phụ lục A.3 — chỉ dùng nội bộ cho nhánh LLM dự phòng."""

    model_config = ConfigDict(extra="forbid")

    clauses: list[DieuKhoan]


def _cat_chu_ky(noi_dung: str) -> str:
    """Bỏ phần chữ ký ở cuối điều khoản cuối (dòng ngắn chỉ ghi 'Bên A', 'ĐẠI DIỆN BÊN B', 'Ký tên', ...).

    shortcut: chỉ nhận dòng chữ ký ngắn (≤ 45 ký tự) ở dòng đầu khớp; hợp đồng trình bày lạ thì phải sửa tay.
    """
    dong = noi_dung.split("\n")
    for i, d in enumerate(dong):
        gon = d.strip().lower()
        if len(gon) <= _DAI_TOI_DA_DONG_CHU_KY and gon.startswith(_CHU_KY_DAU):
            return "\n".join(dong[:i]).strip()
    return noi_dung


def _cat_theo_regex(text: str) -> list[DieuKhoan]:
    moc = list(_PATTERN_DIEU.finditer(text))
    if not moc:
        return []
    ra: list[DieuKhoan] = []
    for i, m in enumerate(moc):
        cuoi = moc[i + 1].start() if i + 1 < len(moc) else len(text)
        noi_dung = text[m.start() : cuoi].strip()
        if i + 1 == len(moc):
            noi_dung = _cat_chu_ky(noi_dung)
        if noi_dung:
            ra.append(DieuKhoan(clause_no=int(m.group(1)), content=noi_dung))
    return ra


def _tach_bang_llm(text: str) -> list[DieuKhoan] | None:
    """Nhờ LLM tách theo khuôn A.3. Không dùng được / trả sai khuôn → None để giữ kết quả regex."""
    from app.rag.prompts import SYSTEM_TACH_DIEU_KHOAN, tao_prompt_tach_dieu_khoan
    from app.services import llm_service

    try:
        tra_loi = llm_service._goi_http(SYSTEM_TACH_DIEU_KHOAN, tao_prompt_tach_dieu_khoan(text))
    except Exception as loi:  # LLMUnavailableError, lỗi mạng... — đây là đường dự phòng, không được sập
        logger.warning("Tách điều khoản bằng LLM thất bại, giữ kết quả regex: %s", loi)
        return None

    s = tra_loi.strip()
    if s.startswith("```"):
        s = s.removeprefix("```").removeprefix("json").removesuffix("```").strip()
    try:
        return _KetQuaTachDieuKhoan.model_validate_json(s).clauses
    except (ValidationError, ValueError) as loi:
        logger.warning("LLM trả sai khuôn A.3, giữ kết quả regex: %s", str(loi)[:300])
        return None


def tach_dieu_khoan(working_text: str) -> list[DieuKhoan]:
    """Tách văn bản hợp đồng thành danh sách điều khoản. Hàm THUẦN với DB; LLM chỉ là đường dự phòng."""
    if not working_text or not working_text.strip():
        return []
    text = chuan_hoa_van_ban(working_text)
    ra = _cat_theo_regex(text)
    if len(ra) > 1 or len(text) < NGUONG_VAN_BAN_DAI:
        return ra
    return _tach_bang_llm(text) or ra
