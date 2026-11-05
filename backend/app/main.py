"""Điểm khởi động FastAPI: khai báo app, gắn router, middleware CORS.

Sprint hiện tại:
- Sprint 1: Authentication
- Sprint 2: Contract Generation, Analysis, Chat

Xem: docs/thiet-ke/API_CONTRACT_LexGuardAI.md
"""

import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analysis, auth, chat, contracts


app = FastAPI(
    title="LexGuard AI API",
    description=(
        "Phân tích rủi ro hợp đồng lao động / thuê nhà "
        "theo pháp luật Việt Nam."
    ),
    version="0.1.0-sprint0",
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail and "message" in detail:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": detail["code"],
                    "message": detail["message"],
                    "details": {},
                }
            },
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "HTTP_ERROR",
                "message": str(detail),
                "details": {},
            }
        },
    )


# ---------- CORS ----------
# Cho phép app di động và web admin gọi vào server.
# Danh sách địa chỉ đọc từ biến CORS_ORIGINS trong file .env.
# Nhiều địa chỉ được ngăn cách bằng dấu phẩy.

cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in cors_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- ENDPOINT KIỂM TRA SỨC KHỎE ----------

@app.get("/health", tags=["Hệ thống"])
def health_check():
    """Kiểm tra server còn hoạt động không."""

    return {
        "status": "ok",
        "service": "lexguard-ai-backend",
        "environment": os.getenv("ENVIRONMENT", "development"),
    }


@app.get("/", tags=["Hệ thống"])
def root():
    """Trang gốc — chỉ đường tới tài liệu API."""

    return {
        "message": (
            "LexGuard AI backend đang chạy. "
            "Mở /docs để xem tài liệu API."
        ),
        "docs": "/docs",
    }


# ---------- GẮN ROUTER ----------

# Sprint 1: Authentication
# auth.router không khai báo prefix, vì vậy prefix được khai báo tại đây.
app.include_router(
    auth.router,
    prefix="/api/auth",
    tags=["Xác thực"],
)

# Sprint 2: Analysis (trạng thái/kết quả, xem điều luật) + Chat theo điều khoản.
# Hai router này tự khai báo đường dẫn đầy đủ.
app.include_router(analysis.router, tags=["Phân tích"])
app.include_router(chat.router, tags=["Hỏi đáp"])


# ---------- CONTRACT ----------
#
# API Contract hiện tại quy định:
#   GET  /api/contract-templates
#   POST /api/contracts/generate
#
# Vì hai endpoint có prefix khác nhau,
# router được gắn tại /api thay vì /api/contracts.
app.include_router(
    contracts.router,
    prefix="/api",
    tags=["Hợp đồng"],
)


# ---------- CÁC ROUTER SPRINT TIẾP THEO ----------
# from app.api import history, admin
#
# app.include_router(history.router, prefix="/api/history", tags=["Lịch sử"])
# app.include_router(admin.router,   prefix="/api/admin",   tags=["Quản trị"])