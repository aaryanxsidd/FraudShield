from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import QueuePool, StaticPool

from app.core.config import settings


def build_engine(database_url: str | None = None) -> Engine:
    url = database_url or settings.DATABASE_URL

    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        if ":memory:" in url:
            engine = create_engine(
                url,
                connect_args=connect_args,
                poolclass=StaticPool,
                echo=settings.DB_ECHO,
                future=True,
            )
        else:
            engine = create_engine(
                url,
                connect_args=connect_args,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_timeout=settings.DB_POOL_TIMEOUT,
                pool_pre_ping=settings.DB_POOL_PRE_PING,
                echo=settings.DB_ECHO,
                future=True,
            )

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

        return engine

    # PostgreSQL Engine with explicit QueuePool Connection Pooling
    return create_engine(
        url,
        poolclass=QueuePool,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
        echo=settings.DB_ECHO,
        future=True,
    )


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_pool_status() -> dict[str, Any]:
    pool = engine.pool
    status: dict[str, Any] = {
        "dialect": engine.dialect.name,
        "pool_class": pool.__class__.__name__,
    }
    if hasattr(pool, "size"):
        status["pool_size"] = pool.size()
    if hasattr(pool, "checkedin"):
        status["checked_in"] = pool.checkedin()
    if hasattr(pool, "checkedout"):
        status["checked_out"] = pool.checkedout()
    if hasattr(pool, "overflow"):
        status["overflow"] = pool.overflow()
    return status
