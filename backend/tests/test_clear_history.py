"""Clearing the audit log deletes only the caller's own records."""

from datetime import UTC, datetime

import pytest
from httpx import AsyncClient

from app.models.diagnosis import Diagnosis

HISTORY = "/api/v1/diagnose/history"
PASSWORD = "Tr1cky-Lantern-Moss"


async def _login(client: AsyncClient, email: str) -> tuple[str, dict[str, str]]:
    res = await client.post("/api/v1/auth/register", json={"email": email, "password": PASSWORD})
    data = res.json()["data"]
    return data["user"]["id"], {"Authorization": f"Bearer {data['token']['access_token']}"}


async def _add_records(db_session, user_id: str, n: int) -> None:
    for i in range(n):
        db_session.add(
            Diagnosis(
                user_id=user_id,
                image_filename=f"img{i}.jpg",
                verdict="INFECTED",
                infection_subtype="Tinea Corporis (Body Ringworm)",
                confidence_score=0.8,
                probability_breakdown={},
                inference_latency_ms=10.0,
                device_used="cpu",
                created_at=datetime.now(UTC),
            )
        )
    await db_session.commit()


@pytest.mark.asyncio
async def test_clear_history_removes_only_own_records(
    async_client: AsyncClient, db_session
) -> None:
    alice_id, alice = await _login(async_client, "alice@clinic.org")
    bob_id, bob = await _login(async_client, "bob@clinic.org")
    await _add_records(db_session, alice_id, 3)
    await _add_records(db_session, bob_id, 2)

    res = await async_client.delete(HISTORY, headers=alice)
    assert res.status_code == 200
    assert res.json()["data"]["deleted_records"] == 3

    alice_hist = (await async_client.get(HISTORY, headers=alice)).json()["data"]
    bob_hist = (await async_client.get(HISTORY, headers=bob)).json()["data"]
    assert alice_hist["total_records"] == 0
    assert bob_hist["total_records"] == 2  # untouched

    # Clearing an already-empty log is fine.
    again = await async_client.delete(HISTORY, headers=alice)
    assert again.json()["data"]["deleted_records"] == 0


@pytest.mark.asyncio
async def test_clear_history_requires_sign_in(async_client: AsyncClient) -> None:
    res = await async_client.delete(HISTORY)
    assert res.status_code == 401
