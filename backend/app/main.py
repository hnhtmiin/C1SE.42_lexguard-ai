"""Điểm khởi động FastAPI: khai báo app, router và CORS.

Sprint hiện tại:
- Authentication
- Contract Generation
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


# ---------- ENDPOINT KIỂM TRA SỨC KHOẺ ----------
@app.get("/health", tags=["Hệ thống"])
def health_check():
    """Kiểm tra server còn sống không."""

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


# ---------- AUTHENTICATION ----------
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