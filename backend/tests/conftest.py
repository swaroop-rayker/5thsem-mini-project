"""Pytest configuration and test client fixtures with real SQLite database."""

from collections.abc import AsyncGenerator

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db_session
from app.core.rate_limit import auth_limiter
from app.main import app


@pytest.fixture(autouse=True)
def isolate_external_state(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """Fresh rate-limit counters and caches per test; no real network unless a test opts in."""
    from app.services import email_sender, medlineplus

    auth_limiter.reset()
    # No email provider unless a test configures one; never reach the real Brevo API.
    monkeypatch.setattr(get_settings(), "BREVO_API_KEY", "")
    monkeypatch.setattr(get_settings(), "EMAIL_SENDER", "")
    monkeypatch.setattr(
        email_sender,
        "_transport",
        httpx.MockTransport(lambda request: httpx.Response(599, text="network disabled in tests")),
    )
    monkeypatch.setattr(get_settings(), "EMAIL_DNS_CHECK", False)
    monkeypatch.setattr(get_settings(), "MEDLINEPLUS_ENABLED", False)
    monkeypatch.setattr(
        get_settings(), "MEDLINEPLUS_CACHE_FILE", str(tmp_path / "medlineplus_cache.json")
    )
    medlineplus.reset_cache()
    # Any accidental real request fails fast instead of hitting the internet.
    monkeypatch.setattr(
        medlineplus,
        "_transport",
        httpx.MockTransport(lambda request: httpx.Response(599, text="network disabled in tests")),
    )

# Real SQLite in-memory test database with WAL emulation
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    future=True,
)

test_session_factory = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@pytest.fixture(autouse=True)
async def setup_test_database() -> AsyncGenerator[None, None]:
    """Sets up fresh database schema for each test session and tears down afterward."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides a transactional session directly against the test database."""
    async with test_session_factory() as session:
        yield session


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Provides an asynchronous HTTP test client bound to FastAPI with test DB."""

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override_get_db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    app.dependency_overrides.clear()
