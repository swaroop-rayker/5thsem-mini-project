"""Database engine, session management, and SQLite WAL pragma configuration."""

from collections.abc import AsyncGenerator

from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""

    pass


# Configure SQLite connection PRAGMAs for Write-Ahead Logging (WAL) and foreign keys
@event.listens_for(Engine, "connect")
def configure_sqlite_pragmas(dbapi_connection: object, connection_record: object) -> None:
    """Enforces SQLite WAL mode, foreign keys, and synchronous safety."""
    cursor = getattr(dbapi_connection, "cursor", None)
    if cursor is not None and callable(cursor):
        c = cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA synchronous=NORMAL;")
        c.execute("PRAGMA foreign_keys=ON;")
        c.execute("PRAGMA busy_timeout=5000;")
        c.close()


def create_app_engine(database_url: str | None = None) -> AsyncEngine:
    """Creates a configured async SQLAlchemy engine."""
    url = database_url or settings.DATABASE_URL
    return create_async_engine(
        url,
        echo=False,
        future=True,
    )


engine = create_app_engine()

async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency injector providing an async database session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db(engine_instance: AsyncEngine | None = None) -> None:
    """Initializes all relational schema tables if not already present."""
    eng = engine_instance or engine
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate_add_columns)


def _migrate_add_columns(sync_conn: Connection) -> None:
    """Adds columns introduced after the first release (create_all never alters tables).

    users.is_verified: existing accounts predate email verification, so they are
    marked verified (server default 1); new rows get the ORM default (False).
    """
    columns = {col["name"] for col in inspect(sync_conn).get_columns("users")}
    if "is_verified" not in columns:
        sync_conn.execute(
            text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN NOT NULL DEFAULT 1")
        )
