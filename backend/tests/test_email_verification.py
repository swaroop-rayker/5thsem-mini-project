"""Email verification and emailed password reset (Brevo mocked; no real network)."""

import json
import re
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings
from app.core.database import init_db
from app.models.email_verification import EmailVerificationToken
from app.services import email_sender

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
VERIFY = "/api/v1/auth/verify-email"
RESEND = "/api/v1/auth/resend-verification"
FORGOT = "/api/v1/auth/forgot-password"
RESET = "/api/v1/auth/reset-password"
PASSWORD = "Tr1cky-Lantern-Moss"


async def _register(client: AsyncClient, email: str):
    return await client.post(REGISTER, json={"email": email, "password": PASSWORD})


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """Configures a provider and captures every Brevo request."""
    settings = get_settings()
    monkeypatch.setattr(settings, "BREVO_API_KEY", "test-brevo-key")
    monkeypatch.setattr(settings, "EMAIL_SENDER", "sender@example.org")
    monkeypatch.setattr(settings, "PUBLIC_APP_URL", "https://app.example.test")
    sent: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL(email_sender.BREVO_SEND_URL)
        assert request.headers["api-key"] == "test-brevo-key"
        sent.append(json.loads(request.content))
        return httpx.Response(201, json={"messageId": "<id@brevo>"})

    monkeypatch.setattr(email_sender, "_transport", httpx.MockTransport(handler))
    return sent


def _token_from(mail: dict, param: str) -> str:
    match = re.search(rf"\?{param}=([A-Za-z0-9_\-]+)", mail["textContent"])
    assert match, mail["textContent"]
    return match.group(1)


# --- Without a provider: today's behaviour ------------------------------------------------


@pytest.mark.asyncio
async def test_no_provider_keeps_instant_login_and_dev_token(async_client: AsyncClient) -> None:
    res = await _register(async_client, "plain@clinic.org")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["token"]["access_token"]
    assert data["verification_required"] is False
    assert data["user"]["is_verified"] is False
    dev_token = data["dev_verification_token"]
    assert dev_token  # development only

    # Unverified accounts can still log in when no email can be delivered.
    login = await async_client.post(LOGIN, json={"email": "plain@clinic.org", "password": PASSWORD})
    assert login.status_code == 200

    verified = await async_client.post(VERIFY, json={"token": dev_token})
    assert verified.status_code == 200
    assert verified.json()["data"]["user"]["is_verified"] is True
    assert verified.json()["data"]["token"]["access_token"]

    reuse = await async_client.post(VERIFY, json={"token": dev_token})
    assert reuse.status_code == 422
    assert reuse.json()["error"]["code"] == "VERIFY_TOKEN_INVALID"


@pytest.mark.asyncio
async def test_no_provider_hides_tokens_outside_development(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "ENVIRONMENT", "production")
    res = await _register(async_client, "prod@clinic.org")
    assert res.json()["data"]["dev_verification_token"] is None
    forgot = await async_client.post(FORGOT, json={"email": "prod@clinic.org"})
    assert forgot.json()["data"]["dev_reset_token"] is None


# --- With Brevo configured ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_provider_requires_verification_before_login(
    async_client: AsyncClient, outbox: list[dict]
) -> None:
    res = await _register(async_client, "new.user@clinic.org")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["token"] is None
    assert data["verification_required"] is True
    assert data["verification_email_sent"] is True
    assert data["dev_verification_token"] is None

    assert len(outbox) == 1
    mail = outbox[0]
    assert mail["to"] == [{"email": "new.user@clinic.org"}]
    assert mail["sender"]["email"] == "sender@example.org"
    assert "https://app.example.test/?verify=" in mail["textContent"]
    assert "https://app.example.test/?verify=" in mail["htmlContent"]

    blocked = await async_client.post(
        LOGIN, json={"email": "new.user@clinic.org", "password": PASSWORD}
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "AUTH_EMAIL_NOT_VERIFIED"

    verified = await async_client.post(VERIFY, json={"token": _token_from(mail, "verify")})
    assert verified.status_code == 200
    assert verified.json()["data"]["token"]["access_token"]

    ok = await async_client.post(LOGIN, json={"email": "new.user@clinic.org", "password": PASSWORD})
    assert ok.status_code == 200
    assert ok.json()["data"]["user"]["is_verified"] is True


@pytest.mark.asyncio
async def test_provider_failure_is_reported_not_raised(
    async_client: AsyncClient, outbox: list[dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        email_sender,
        "_transport",
        httpx.MockTransport(lambda r: httpx.Response(401, json={"message": "bad key"})),
    )
    res = await _register(async_client, "unlucky@clinic.org")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["verification_required"] is True
    assert data["verification_email_sent"] is False
    assert data["dev_verification_token"] is None


@pytest.mark.asyncio
async def test_resend_only_mails_unverified_accounts_and_answers_generically(
    async_client: AsyncClient, outbox: list[dict]
) -> None:
    await _register(async_client, "pending@clinic.org")
    assert len(outbox) == 1

    for email in ("pending@clinic.org", "nobody@clinic.org"):
        res = await async_client.post(RESEND, json={"email": email})
        assert res.status_code == 200
        assert "If an unverified account exists" in res.json()["data"]["message"]
    assert len(outbox) == 2  # only the real, unverified account got a new link

    await async_client.post(VERIFY, json={"token": _token_from(outbox[-1], "verify")})
    await async_client.post(RESEND, json={"email": "pending@clinic.org"})
    assert len(outbox) == 2  # already verified: nothing sent


@pytest.mark.asyncio
async def test_expired_verification_token_rejected(
    async_client: AsyncClient, db_session, outbox: list[dict]
) -> None:
    await _register(async_client, "slow@clinic.org")
    record = (await db_session.execute(select(EmailVerificationToken))).scalar_one()
    record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.commit()

    res = await async_client.post(VERIFY, json={"token": _token_from(outbox[0], "verify")})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VERIFY_TOKEN_EXPIRED"


@pytest.mark.asyncio
async def test_password_reset_link_arrives_by_email(
    async_client: AsyncClient, outbox: list[dict]
) -> None:
    await _register(async_client, "forgetful@clinic.org")
    outbox.clear()

    res = await async_client.post(FORGOT, json={"email": "forgetful@clinic.org"})
    assert res.status_code == 200
    assert res.json()["data"]["dev_reset_token"] is None  # emailed, never returned
    assert len(outbox) == 1
    mail = outbox[0]
    assert mail["subject"] == "Reset your password"
    token = _token_from(mail, "reset")

    reset = await async_client.post(
        RESET, json={"token": token, "new_password": "N3w-Harbour-Kite"}
    )
    assert reset.status_code == 200

    # The emailed link proved mailbox ownership, so login now works without a separate verify.
    login = await async_client.post(
        LOGIN, json={"email": "forgetful@clinic.org", "password": "N3w-Harbour-Kite"}
    )
    assert login.status_code == 200
    assert login.json()["data"]["user"]["is_verified"] is True


@pytest.mark.asyncio
async def test_unknown_email_gets_no_reset_mail(
    async_client: AsyncClient, outbox: list[dict]
) -> None:
    res = await async_client.post(FORGOT, json={"email": "ghost@clinic.org"})
    assert res.status_code == 200
    assert outbox == []


# --- Schema migration ---------------------------------------------------------------------


@pytest.mark.asyncio
async def test_init_db_adds_is_verified_and_grandfathers_existing_users(tmp_path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'old.sqlite3'}")
    async with engine.begin() as conn:
        # Users table as it existed before email verification.
        await conn.execute(
            text(
                "CREATE TABLE users (id VARCHAR(36) PRIMARY KEY, email VARCHAR(255) NOT NULL, "
                "password_hash VARCHAR(255) NOT NULL, full_name VARCHAR(120), "
                "is_active BOOLEAN NOT NULL, created_at DATETIME NOT NULL, "
                "updated_at DATETIME NOT NULL)"
            )
        )
        await conn.execute(
            text(
                "INSERT INTO users VALUES ('u1', 'old@clinic.org', 'x', NULL, 1, "
                "'2026-01-01', '2026-01-01')"
            )
        )

    await init_db(engine)
    await init_db(engine)  # idempotent

    async with engine.connect() as conn:
        value = (await conn.execute(text("SELECT is_verified FROM users WHERE id='u1'"))).scalar()
        tables = (
            await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        ).scalars()
        assert value == 1
        assert "email_verification_tokens" in set(tables)
    await engine.dispose()
