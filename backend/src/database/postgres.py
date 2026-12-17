"""SQLAlchemy database setup for authentication and app data."""

from __future__ import annotations

import os
from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from dotenv import load_dotenv

PROJECT_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url.startswith("postgresql+"):
        raise ValueError("DATABASE_URL must point to PostgreSQL.")
    return url


def create_database_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args)


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """Verify schema availability; apply schema with Alembic separately."""
    with engine.connect() as connection:
        for table in ("users", "transactions", "tasks", "domain_records", "hitl_approvals"):
            connection.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))


if __name__ == "__main__":
    init_db()
    print("✅ PostgreSQL schema is ready.")
