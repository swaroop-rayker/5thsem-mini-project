"""Integration tests for authentication, registration, and password recovery."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(async_client: AsyncClient) -> None:
    """Verifies that a valid user registration returns 201 with JWT token per F1.AC1."""
    payload = {
        "email": "dr.sharma@hospital.org",
        "password": "StrongPassword123",
        "full_name": "Dr. Ananya Sharma",
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["success"] is True
    assert data["data"]["user"]["email"] == "dr.sharma@hospital.org"
    assert data["data"]["user"]["full_name"] == "Dr. Ananya Sharma"
    assert "access_token" in data["data"]["token"]
    assert data["data"]["token"]["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_weak_password_fails(async_client: AsyncClient) -> None:
    """Verifies that password complexity rules are strictly enforced per F1.AC1."""
    # Lacks digit
    payload = {
        "email": "weak@hospital.org",
        "password": "PasswordOnly",
    }
    response = await async_client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "REQUEST_VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_register_duplicate_email_fails(async_client: AsyncClient) -> None:
    """Verifies that duplicate account registrations are rejected with typed error."""
    payload = {
        "email": "duplicate@hospital.org",
        "password": "StrongPassword123",
    }
    res1 = await async_client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == 201

    res2 = await async_client.post("/api/v1/auth/register", json=payload)
    assert res2.status_code == 422
    data2 = res2.json()
    assert data2["success"] is False
    assert data2["error"]["code"] == "AUTH_EMAIL_EXISTS"


@pytest.mark.asyncio
async def test_login_success_and_wrong_password(async_client: AsyncClient) -> None:
    """Verifies login credential checks per F1.AC3."""
    reg_payload = {
        "email": "clinician@clinic.in",
        "password": "CorrectPassword99",
    }
    await async_client.post("/api/v1/auth/register", json=reg_payload)

    # Valid Login
    login_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "clinician@clinic.in", "password": "CorrectPassword99"},
    )
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert login_data["success"] is True
    assert "access_token" in login_data["data"]["token"]

    # Wrong Password
    bad_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": "clinician@clinic.in", "password": "WrongPassword99"},
    )
    assert bad_login.status_code == 401
    bad_data = bad_login.json()
    assert bad_data["success"] is False
    assert bad_data["error"]["code"] == "AUTH_INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_password_reset_flow(async_client: AsyncClient) -> None:
    """Verifies password reset token generation, delivery, and consumption per F1.AC4 & F1.AC5."""
    email = "researcher@university.edu"
    reg_payload = {
        "email": email,
        "password": "InitialPassword123",
    }
    await async_client.post("/api/v1/auth/register", json=reg_payload)

    # Request reset link
    forgot_res = await async_client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert forgot_res.status_code == 200
    forgot_data = forgot_res.json()
    raw_token = forgot_data["data"]["dev_reset_token"]
    assert raw_token is not None

    # Reset with new password
    reset_payload = {
        "token": raw_token,
        "new_password": "NewSecretPassword456",
    }
    reset_res = await async_client.post("/api/v1/auth/reset-password", json=reset_payload)
    assert reset_res.status_code == 200

    # Old password must fail
    old_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "InitialPassword123"},
    )
    assert old_login.status_code == 401

    # New password must succeed
    new_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "NewSecretPassword456"},
    )
    assert new_login.status_code == 200

    # Attempting to re-use consumed token must fail
    reuse_res = await async_client.post("/api/v1/auth/reset-password", json=reset_payload)
    assert reuse_res.status_code == 422
    assert reuse_res.json()["error"]["code"] == "RESET_TOKEN_INVALID"

