"""Integration tests for user profile management and settings preferences."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_my_profile_authenticated(async_client: AsyncClient) -> None:
    """Verifies that an authenticated user can retrieve their profile per F5.AC1."""
    reg_payload = {
        "email": "doctor@vtu.ac.in",
        "password": "StrongPassword123",
        "full_name": "Dr. Ramesh",
    }
    reg_res = await async_client.post("/api/v1/auth/register", json=reg_payload)
    token = reg_res.json()["data"]["token"]["access_token"]

    headers = {"Authorization": f"Bearer {token}"}
    profile_res = await async_client.get("/api/v1/users/me", headers=headers)
    assert profile_res.status_code == 200

    data = profile_res.json()["data"]
    assert data["email"] == "doctor@vtu.ac.in"
    assert data["full_name"] == "Dr. Ramesh"
    assert data["total_diagnoses"] == 0


@pytest.mark.asyncio
async def test_get_my_profile_unauthenticated_fails(async_client: AsyncClient) -> None:
    """Verifies that unauthenticated requests to protected routes fail with 401."""
    response = await async_client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_UNAUTHORIZED"


@pytest.mark.asyncio
async def test_change_password_authenticated(async_client: AsyncClient) -> None:
    """Verifies authenticated password change per F5.AC2."""
    email = "passchange@clinic.org"
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "OldPassword123"},
    )
    token = reg_res.json()["data"]["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Wrong current password fails
    bad_change = await async_client.put(
        "/api/v1/users/me/password",
        json={"current_password": "IncorrectPassword", "new_password": "NewPassword789"},
        headers=headers,
    )
    assert bad_change.status_code == 422
    assert bad_change.json()["error"]["code"] == "AUTH_CURRENT_PASSWORD_INCORRECT"

    # Correct current password succeeds
    good_change = await async_client.put(
        "/api/v1/users/me/password",
        json={"current_password": "OldPassword123", "new_password": "NewPassword789"},
        headers=headers,
    )
    assert good_change.status_code == 200

    # Login with new password
    new_login = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "NewPassword789"},
    )
    assert new_login.status_code == 200


@pytest.mark.asyncio
async def test_user_preferences_theme_update(async_client: AsyncClient) -> None:
    """Verifies workspace theme customization per F5.AC3."""
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "themeuser@clinic.org", "password": "ThemePassword123"},
    )
    token = reg_res.json()["data"]["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Initial preference is dark
    get_res = await async_client.get("/api/v1/users/me/preferences", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["data"]["theme"] == "dark"

    # Update to high-contrast
    put_res = await async_client.put(
        "/api/v1/users/me/preferences",
        json={"theme": "high-contrast"},
        headers=headers,
    )
    assert put_res.status_code == 200
    assert put_res.json()["data"]["theme"] == "high-contrast"

