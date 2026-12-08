"""Security tests: reset-token exposure, email deliverability, password policy, rate limits."""

import email_validator
import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.core import email_checks
from app.core.config import DEFAULT_DEV_SECRET_KEY, Settings, get_settings
from app.core.password_policy import password_problems

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
FORGOT = "/api/v1/auth/forgot-password"
GOOD_PASSWORD = "Tr1cky-Lantern-Moss"


async def _register(client: AsyncClient, email: str, password: str = GOOD_PASSWORD):
    return await client.post(REGISTER, json={"email": email, "password": password})


# --- Password reset token exposure -------------------------------------------------------


@pytest.mark.asyncio
async def test_reset_token_hidden_outside_development(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Outside development the token must never reach the caller (body or headers)."""
    await _register(async_client, "victim@clinic.org")
    monkeypatch.setattr(get_settings(), "ENVIRONMENT", "production")

    res = await async_client.post(FORGOT, json={"email": "victim@clinic.org"})

    assert res.status_code == 200
    assert res.json()["data"]["dev_reset_token"] is None
    assert "x-dev-reset-token" not in res.headers


@pytest.mark.asyncio
async def test_forgot_password_same_answer_for_unknown_email(async_client: AsyncClient) -> None:
    """The response must not reveal whether an account exists."""
    res = await async_client.post(FORGOT, json={"email": "nobody@clinic.org"})
    assert res.status_code == 200
    assert res.json()["data"]["dev_reset_token"] is None
    assert "If an account exists" in res.json()["data"]["message"]


# --- Email validation ------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_email",
    [
        "plainaddress",
        "a@b",
        "a@@b.com",
        "user@example..com",
        "user name@gmail.com",
        "user@localhost",
    ],
)
async def test_register_rejects_malformed_email(async_client: AsyncClient, bad_email: str) -> None:
    res = await _register(async_client, bad_email)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "REQUEST_VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_register_rejects_undeliverable_domain(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Syntactically valid but non-existent domains are rejected when the DNS check is on."""
    monkeypatch.setattr(get_settings(), "EMAIL_DNS_CHECK", True)

    real_validate = email_validator.validate_email

    def fake_validate(email: str, **kwargs):
        if not kwargs.get("check_deliverability"):  # pydantic's syntax-only call
            return real_validate(email, **kwargs)
        domain = email.split("@")[1]
        if domain in {"qzx-no-such-domain.com", "nosuchhost.gmail.com"}:
            raise email_validator.EmailUndeliverableError(
                f"The domain name {domain} does not exist."
            )
        return None

    monkeypatch.setattr(email_checks.email_validator, "validate_email", fake_validate)

    for email in ("someone@qzx-no-such-domain.com", "someone@nosuchhost.gmail.com"):
        res = await _register(async_client, email)
        assert res.status_code == 422, email
        assert res.json()["error"]["code"] == "AUTH_EMAIL_UNDELIVERABLE"

    # Real subdomains with mail DNS are accepted.
    ok = await _register(async_client, "dr.rao@mail.aiims.edu")
    assert ok.status_code == 201


@pytest.mark.asyncio
async def test_dns_failure_does_not_block_registration(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If DNS itself is broken, real users must still be able to register."""
    monkeypatch.setattr(get_settings(), "EMAIL_DNS_CHECK", True)

    real_validate = email_validator.validate_email

    def broken_resolver(email: str, **kwargs):
        if not kwargs.get("check_deliverability"):  # pydantic's syntax-only call
            return real_validate(email, **kwargs)
        raise OSError("resolver unavailable")

    monkeypatch.setattr(email_checks.email_validator, "validate_email", broken_resolver)
    res = await _register(async_client, "someone@clinic.org")
    assert res.status_code == 201


# --- Password policy ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "weak",
    [
        "short1A",  # too short
        "alllowercase1",  # no uppercase
        "ALLUPPERCASE1",  # no lowercase
        "NoDigitsHere",  # no digit
        "Password1",  # common
        "Password123",  # common
        "P@ssw0rd",  # common
        "A1" + "x" * 127,  # longer than 128
    ],
)
def test_password_policy_rejects_weak(weak: str) -> None:
    assert password_problems(weak)


def test_password_policy_rejects_email_username() -> None:
    assert password_problems("Swaroop2026x", email="swaroop@gmail.com")
    assert not password_problems("Tr1cky-Lantern-Moss", email="swaroop@gmail.com")


@pytest.mark.asyncio
async def test_register_rejects_weak_and_oversized_passwords(async_client: AsyncClient) -> None:
    for pw in ("Password123", "ALLUPPERCASE1", "A1b" + "x" * 200, "Clinician99x"):
        res = await _register(async_client, "clinician@clinic.org", pw)
        assert res.status_code == 422, pw


@pytest.mark.asyncio
async def test_password_is_stored_hashed_not_encrypted(
    async_client: AsyncClient, db_session
) -> None:
    from sqlalchemy import select

    from app.models.user import User

    await _register(async_client, "hash.check@clinic.org")
    user = (
        await db_session.execute(select(User).where(User.email == "hash.check@clinic.org"))
    ).scalar_one()
    assert user.password_hash.startswith("$argon2id$")
    assert GOOD_PASSWORD not in user.password_hash


# --- Rate limiting -----------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_locks_after_repeated_failures(async_client: AsyncClient) -> None:
    await _register(async_client, "target@clinic.org")

    for _ in range(5):
        bad = await async_client.post(
            LOGIN, json={"email": "target@clinic.org", "password": "Wrong1Pass"}
        )
        assert bad.status_code == 401

    locked = await async_client.post(
        LOGIN, json={"email": "target@clinic.org", "password": GOOD_PASSWORD}
    )
    assert locked.status_code == 429
    assert locked.json()["error"]["code"] == "RATE_LIMITED"
    assert int(locked.headers["retry-after"]) > 0


@pytest.mark.asyncio
async def test_successful_login_clears_failure_counter(async_client: AsyncClient) -> None:
    await _register(async_client, "forgetful@clinic.org")
    for _ in range(4):
        await async_client.post(
            LOGIN, json={"email": "forgetful@clinic.org", "password": "Wrong1Pass"}
        )
    ok = await async_client.post(
        LOGIN, json={"email": "forgetful@clinic.org", "password": GOOD_PASSWORD}
    )
    assert ok.status_code == 200
    # Counter cleared: another 4 failures still do not lock the account.
    for _ in range(4):
        res = await async_client.post(
            LOGIN, json={"email": "forgetful@clinic.org", "password": "Wrong1Pass"}
        )
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_forgot_password_rate_limited_per_email(async_client: AsyncClient) -> None:
    for _ in range(3):
        res = await async_client.post(FORGOT, json={"email": "spam@clinic.org"})
        assert res.status_code == 200
    blocked = await async_client.post(FORGOT, json={"email": "spam@clinic.org"})
    assert blocked.status_code == 429


# --- Secret key guard ------------------------------------------------------------------------


def test_production_refuses_default_or_short_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", SECRET_KEY=DEFAULT_DEV_SECRET_KEY)
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", SECRET_KEY="too-short")
    assert Settings(ENVIRONMENT="production", SECRET_KEY="k" * 64).SECRET_KEY == "k" * 64
