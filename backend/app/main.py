
"""Main FastAPI application."""

import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, analysis, auth, chat, contracts, history
from app.core.config import settings


app = FastAPI(
    title="LexGuard AI API",
    description=(
        "Analyze risks in Vietnamese labor and rental contracts "
        "according to Vietnamese law."
    ),
    version="0.1.0-sprint0",
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    """Return a consistent error response without discarding details."""

    detail = exc.detail

    if isinstance(detail, dict):
        code = detail.get("code", "HTTP_ERROR")
        message = detail.get("message", "An error occurred.")

        # Preserve additional fields such as errors and warnings.
        details = {
            key: value
            for key, value in detail.items()
            if key not in {"code", "message"}
        }

        if "details" in details and len(details) == 1:
            details = details["details"]

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code,
                    "message": message,
                    "details": details,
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

# Đọc qua Settings để giá trị trong backend/.env có tác dụng (os.getenv không đọc .env).
cors_origins = settings.CORS_ORIGINS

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


# ---------- HEALTH CHECK ----------

@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": "lexguard-ai-backend",
        "environment": os.getenv("ENVIRONMENT", "development"),
    }


@app.get("/", tags=["System"])
def root():
    return {
        "message": "LexGuard AI backend is running.",
        "docs": "/docs",
    }


# ---------- AUTHENTICATION ----------

app.include_router(
    auth.router,
    prefix="/api/auth",
    tags=["Authentication"],
)


# ---------- ANALYSIS AND CHAT ----------

app.include_router(
    analysis.router,
    tags=["analysis"],
)

app.include_router(
    chat.router,
    tags=["chat"],
)


# ---------- CONTRACT ----------

app.include_router(
    contracts.router,
    prefix="/api",
    tags=["Contracts"],
)


# ---------- PERSONAL HISTORY ----------

app.include_router(
    history.router,
    prefix="/api/history",
    tags=["History"],
)


# ---------- ADMIN ----------

app.include_router(
    admin.router,
    tags=["Admin Statistics"],
)
