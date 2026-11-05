"""Điểm khởi động FastAPI: khai báo app, gắn router, middleware CORS.

Sprint hiện tại:
- Sprint 1: Authentication
- Sprint 2: Contract Generation

Xem: docs/thiet-ke/API_CONTRACT_LexGuardAI.md
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, contracts


app = FastAPI(
    title="LexGuard AI API",
    description=(
        "Phân tích rủi ro hợp đồng lao động / thuê nhà "
        "theo pháp luật Việt Nam."
    ),
    version="0.1.0-sprint0",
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
        "environment": os.getenv(
            "ENVIRONMENT",
            "development",
        ),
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
# Chỉ kích hoạt khi các router tương ứng đã hoàn thành.

# from app.api import analysis, chat, history, admin

# app.include_router(
#     analysis.router,
#     prefix="/api/analysis",
#     tags=["Phân tích"],
# )

# app.include_router(
#     chat.router,
#     prefix="/api/chat",
#     tags=["Hỏi đáp"],
# )

# app.include_router(
#     history.router,
#     prefix="/api/history",
#     tags=["Lịch sử"],
# )

# app.include_router(
#     admin.router,
#     prefix="/api/admin",
#     tags=["Quản trị"],
# )