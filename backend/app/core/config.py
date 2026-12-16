"""Đọc biến từ file .env vào chương trình. Nơi duy nhất được đọc .env."""
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ---------- 1. Database ----------
    DATABASE_URL: str

    # ---------- 2. Redis (hàng đợi cho Celery) ----------
    REDIS_URL: str = "redis://localhost:6379/0"

    # ---------- 3. Bảo mật / JWT ----------
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 30
    REFRESH_TOKEN_DAYS: int = 14

    # ---------- 4. Mô hình ngôn ngữ (LLM) ----------
    LLM_PROVIDER: str = "anthropic"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""
    LLM_TEMPERATURE: float = 0.1
    LLM_TIMEOUT_SECONDS: int = 60
    LLM_BASE_URL: str = ""  # để trống = địa chỉ mặc định của nhà cung cấp
    LLM_MAX_TOKENS: int = 1024

    # ---------- 5. Neo4j ----------
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "lexguard123"

    # ---------- 6. FAISS + embedding ----------
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    EMBEDDING_DIMENSION: int = 384
    FAISS_INDEX_PATH: str = "./data/faiss.index"

    # ---------- 7. Tham số GraphRAG ----------
    RAG_VECTOR_TOP_K: int = 3
    RAG_GRAPH_MAX_HOP: int = 1
    RAG_GRAPH_PER_NODE: int = 2
    RAG_MAX_CONTEXT: int = 8
    # Điểm vector cao nhất dưới ngưỡng này → INSUFFICIENT_EVIDENCE, không gọi LLM. 0 = tắt (chờ task V7 chọn ngưỡng).
    RAG_MIN_SCORE: float = 0.0

    # ---------- 8. OCR ----------
    TESSERACT_CMD: str = "tesseract"
    TESSDATA_PREFIX: str | None = None
    OCR_LANGUAGE: str = "vie"
    OCR_FEATURES: str = "auto"
    OCR_PSM: int = 3
    OCR_GPU_BATCH_SIZE: int = Field(default=8, ge=1, le=64)
    OCR_GPU_CANVAS_SIZE: int = Field(default=2560, ge=1024, le=4096)
    OCR_TESSDATA_BEST: str | None = None
    OCR_USER_WORDS: str | None = None
    OCR_USER_PATTERNS: str | None = None

    # ---------- 9. Đăng nhập Google ----------
    GOOGLE_CLIENT_ID: str = ""

    # ---------- 10. Quy tắc nghiệp vụ ----------
    SESSION_TTL_HOURS: int = 24
    MAX_UPLOAD_MB: int = 10
    CHAT_MAX_QUESTIONS: int = 20

    # ---------- 11. Môi trường chạy ----------
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:3000"

    #----------- 12. SMTP (gửi email) ----------
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None
    SMTP_FROM_NAME: str = "LexGuard AI"
settings = Settings()
