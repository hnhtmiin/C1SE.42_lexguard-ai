"""
Alembic đọc file này mỗi khi chạy lệnh tạo/áp dụng migration.
Nhiệm vụ: lấy chuỗi kết nối database từ .env, và lấy danh sách
Model (bảng) từ app/models/ để so sánh — từ đó tự sinh ra file
công thức khi có bảng/cột mới.

Hướng dẫn sử dụng đầy đủ: docs/01-CAI-DAT-MOI-TRUONG.md mục B5.
"""
import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Lệnh `alembic` (file .exe trong venv/Scripts trên Windows) KHÔNG tự thêm
# thư mục hiện hành (backend/) vào sys.path như khi chạy `python -m alembic`,
# nên import "app.*" bên dưới sẽ báo ModuleNotFoundError nếu thiếu dòng này.
sys.path.insert(0, os.getcwd())

from app.core.config import settings
from app.core.database import Base

# import toàn bộ model để Alembic "nhìn thấy" hết bảng khi autogenerate
import app.models  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# đọc DATABASE_URL từ .env thay vì hardcode trong alembic.ini
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here for 'autogenerate' support
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well. By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
