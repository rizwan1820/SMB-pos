import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import sessionmaker

from app.database.local_benchmark_guard import (
    RUNTIME,
    verify_local_connection,
)

LOCAL_BENCHMARK = os.getenv("LOCAL_BENCHMARK_MODE") == "1"

if LOCAL_BENCHMARK:
    DATABASE_URL = os.getenv("LOCAL_BENCHMARK_RUNTIME_URL", "")
    verify_local_connection(DATABASE_URL, RUNTIME)
else:
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")

database_url = make_url(DATABASE_URL)

if database_url.drivername in {"postgres", "postgresql", "postgresql+psycopg2"}:
    database_url = database_url.set(drivername="postgresql+psycopg")

engine = create_engine(
    database_url,
    connect_args={
        "sslmode": "disable" if LOCAL_BENCHMARK else "require",
        "connect_timeout": 8,
    },
    pool_pre_ping=True,
    pool_recycle=300,
    pool_timeout=10,
    hide_parameters=True,
    echo=False,
)


def test_connection() -> int:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        return result.scalar()
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)
