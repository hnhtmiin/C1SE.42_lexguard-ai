"""Gọi LLM để phân tích 1 điều khoản theo Phụ lục A.1 — task V4.

Cùng giao thức HTTP đã chạy được trong data/scripts/test_llm_connection.py (anthropic / openai /
openai-compatible), cấu hình từ .env: LLM_PROVIDER, LLM_API_KEY, LLM_MODEL, LLM_BASE_URL,
LLM_TEMPERATURE, LLM_TIMEOUT_SECONDS, LLM_MAX_TOKENS.

Checklist Phụ lục A.5: JSON thuần · validate Pydantic ngay khi nhận · temperature thấp. Sai khuôn → thử
lại 1 lần kèm thông báo lỗi; vẫn sai, hoặc lỗi mạng / hết hạn chờ / 429 / 5xx → LLMUnavailableError
(backend đặt status = failed, error.code = LLM_SERVICE_UNAVAILABLE theo API_CONTRACT mục 4.2).
"""
import http.client
import json
import logging
import time
import urllib.error
import urllib.request

from pydantic import ValidationError

from app.core.config import settings
from app.rag.prompts import (
    SYSTEM_CHAT,
    SYSTEM_PHAN_TICH,
    nhac_sua_khuon,
    tao_prompt_chat,
    tao_prompt_phan_tich,
)
from app.rag.types import LegalContextItem
from app.schemas.llm import LLMChatOutput, LLMClauseOutput

logger = logging.getLogger(__name__)

_OPENAI = {"openai", "openai-compatible", "openai_compatible"}


class LLMUnavailableError(Exception):
    """LLM không dùng được cho lần phân tích này. `code` theo API_CONTRACT (mặc định LLM_SERVICE_UNAVAILABLE)."""

    def __init__(self, message: str, code: str = "LLM_SERVICE_UNAVAILABLE"):
        super().__init__(message)
        self.code = code


def _ma_loi_http(status: int) -> str:
    return {401: "UNAUTHENTICATED", 403: "FORBIDDEN", 429: "RATE_LIMITED"}.get(status, "LLM_SERVICE_UNAVAILABLE")


# Nhà cung cấp free-tier thường trả 503 "service busy, retry in a few seconds" hoặc 429
# vài giây rồi hết — chính con chữ đó nằm giữa một lần đánh giá hàng trăm điều khoản.
# Ngưỡng này chỉ áp cho lỗi tạm thời; lỗi thật (sai key, model không tồn tại) ném ngay.
_MA_THU_LAI = {429, 500, 502, 503, 504}
_SO_LAN_THU_LAI = 3


def _nghi_giay(loi: urllib.error.HTTPError, lan: int) -> float:
    """Ưu tiên Retry-After của nhà cung cấp, không có thì tăng dần 2s -> 4s, trần 60s."""
    try:
        return min(float(loi.headers.get("Retry-After")), 60.0)
    except (TypeError, ValueError, AttributeError):
        return float(2 * lan)


def _goi_http(system: str, user: str) -> str:
    """Gửi 1 request tới nhà cung cấp, trả về phần chữ của câu trả lời. Tách riêng để test thay bằng LLM giả."""
    provider = settings.LLM_PROVIDER.strip().lower()
    if not settings.LLM_API_KEY or not settings.LLM_MODEL:
        raise LLMUnavailableError("Chưa cấu hình LLM_API_KEY / LLM_MODEL trong .env", code="VALIDATION_ERROR")

    if provider in _OPENAI:
        url = f"{(settings.LLM_BASE_URL or 'https://api.openai.com/v1').rstrip('/')}/chat/completions"
        payload = {
            "model": settings.LLM_MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
        }
        headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}", "Content-Type": "application/json"}
    elif provider == "anthropic":
        url = settings.LLM_BASE_URL or "https://api.anthropic.com/v1/messages"
        payload = {
            "model": settings.LLM_MODEL,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
        }
        headers = {"x-api-key": settings.LLM_API_KEY, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}
    else:
        raise LLMUnavailableError(f"LLM_PROVIDER '{provider}' không hỗ trợ", code="VALIDATION_ERROR")

    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    for lan in range(1, _SO_LAN_THU_LAI + 1):
        try:
            with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
                raw = resp.read()
            break
        except urllib.error.HTTPError as loi:  # phải bắt trước URLError/OSError (HTTPError là lớp con)
            if loi.code not in _MA_THU_LAI or lan == _SO_LAN_THU_LAI:
                raise LLMUnavailableError(f"LLM trả HTTP {loi.code}", code=_ma_loi_http(loi.code)) from loi
            nghi = _nghi_giay(loi, lan)
            logger.warning("LLM trả HTTP %d — nghỉ %.0fs rồi thử lại (%d/%d)", loi.code, nghi, lan, _SO_LAN_THU_LAI)
            time.sleep(nghi)
        except (OSError, http.client.HTTPException) as loi:
            # OSError gồm URLError, hết hạn chờ (socket.timeout), mất kết nối giữa chừng (ConnectionResetError)
            if lan == _SO_LAN_THU_LAI:
                raise LLMUnavailableError(f"Không kết nối được LLM: {loi}") from loi
            logger.warning("Không kết nối được LLM (%s) — thử lại (%d/%d)", loi, lan, _SO_LAN_THU_LAI)
            time.sleep(2 * lan)

    try:
        body = json.loads(raw.decode("utf-8"))
    except ValueError as loi:  # vd cổng trung gian trả trang HTML với HTTP 200
        raise LLMUnavailableError(f"Phản hồi LLM không phải JSON: {raw[:200]!r}") from loi

    try:
        if provider in _OPENAI:
            return body["choices"][0]["message"]["content"]
        return "".join(b.get("text", "") for b in body["content"] if b.get("type") == "text")
    except (KeyError, IndexError, TypeError) as loi:
        raise LLMUnavailableError(f"Phản hồi LLM không đúng định dạng nhà cung cấp: {loi}") from loi


def _doc_json(text: str, model=LLMClauseOutput):
    """Bóc ```json ... ``` nếu LLM lỡ bọc markdown, rồi validate đúng khuôn Phụ lục A."""
    s = text.strip()
    if s.startswith("```"):
        s = s.removeprefix("```").removeprefix("json").removesuffix("```").strip()
    if not s.startswith("{") and "{" in s and "}" in s:
        s = s[s.index("{") : s.rindex("}") + 1]  # LLM lỡ viết câu dẫn trước/sau JSON → lấy phần object
    return model.model_validate_json(s)


def danh_gia_dieu_khoan(clause: str, legal_context: list[LegalContextItem]) -> LLMClauseOutput:
    """Phân tích 1 điều khoản. Trả về câu trả lời ĐÃ đúng khuôn A.1 (chưa kiểm chứng source_id —
    việc đó của citation_service). Lỗi → LLMUnavailableError."""
    user = tao_prompt_phan_tich(clause, legal_context)
    loi_truoc = None
    for lan in (1, 2):
        noi_dung = user if loi_truoc is None else user + nhac_sua_khuon(loi_truoc)
        bat_dau = time.perf_counter()
        tra_loi = _goi_http(SYSTEM_PHAN_TICH, noi_dung)
        logger.info("LLM lần %d: %.2f giây", lan, time.perf_counter() - bat_dau)
        try:
            return _doc_json(tra_loi)
        except (ValidationError, ValueError) as loi:
            loi_truoc = str(loi)[:500]
            logger.warning("LLM trả sai khuôn (lần %d): %s", lan, loi_truoc)
    raise LLMUnavailableError(f"LLM trả sai khuôn JSON 2 lần liên tiếp: {loi_truoc}")


def tra_loi_chat(
    clause: str,
    previous_analysis: dict | None,
    recent_chat: list[dict],
    legal_context: list[LegalContextItem],
    question: str,
) -> LLMChatOutput:
    """Hỏi đáp theo điều khoản (Phụ lục A.2). Trả về câu trả lời ĐÃ đúng khuôn
    (chưa kiểm chứng source_id — việc đó của chat_service, giống citation_service bên phân tích).
    Lỗi → LLMUnavailableError."""
    user = tao_prompt_chat(clause, previous_analysis, recent_chat, legal_context, question)
    loi_truoc = None
    for lan in (1, 2):
        noi_dung = user if loi_truoc is None else user + nhac_sua_khuon(loi_truoc)
        bat_dau = time.perf_counter()
        tra_loi = _goi_http(SYSTEM_CHAT, noi_dung)
        logger.info("LLM chat lần %d: %.2f giây", lan, time.perf_counter() - bat_dau)
        try:
            return _doc_json(tra_loi, LLMChatOutput)
        except (ValidationError, ValueError) as loi:
            loi_truoc = str(loi)[:500]
            logger.warning("LLM chat trả sai khuôn (lần %d): %s", lan, loi_truoc)
    raise LLMUnavailableError(f"LLM chat trả sai khuôn JSON 2 lần liên tiếp: {loi_truoc}")
