"""Khởi tạo kết nối PostgreSQL và session."""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency FastAPI: mở session, đảm bảo đóng lại sau khi dùng xong."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
