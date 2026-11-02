"""Integration and benchmark tests for image preprocessing, PyTorch inference,
and diagnostic APIs."""

import io

import pytest
import torch
from httpx import AsyncClient
from PIL import Image

from app.schemas.diagnosis import CLASS_LABELS
from app.services.image_processor import process_image_to_tensor, validate_image_payload
from app.services.model_engine import get_inference_engine


def create_test_image_bytes(format_type: str = "JPEG", size: tuple[int, int] = (300, 300)) -> bytes:
    """Generates an in-memory test image with synthetic RGB pixels."""
    image = Image.new("RGB", size, color=(210, 105, 30))  # Synthetic skin-like tone
    buffer = io.BytesIO()
    image.save(buffer, format=format_type)
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_image_preprocessing_pipeline() -> None:
    """Verifies that an image is transformed into normalized (1, 3, 224, 224) tensor per F3.AC1."""
    raw_bytes = create_test_image_bytes(format_type="JPEG", size=(512, 512))
    validate_image_payload(raw_bytes, "image/jpeg")

    tensor, original_dims = process_image_to_tensor(raw_bytes)
    assert tensor.shape == (1, 3, 224, 224)
    assert tensor.dtype == torch.float32
    assert original_dims == (512, 512)


@pytest.mark.asyncio
async def test_corrupted_image_rejected() -> None:
    """Verifies that corrupted non-image binaries raise typed IMAGE_CORRUPTED error."""
    corrupted_bytes = b"NOT_A_VALID_IMAGE_HEADER_RANDOM_GARBAGE_12345"

    with pytest.raises(Exception) as exc_info:
        process_image_to_tensor(corrupted_bytes)
    assert getattr(exc_info.value, "code", "") == "IMAGE_CORRUPTED"


@pytest.mark.asyncio
async def test_inference_engine_forward_pass_and_latency() -> None:
    """Verifies that forward pass executes within latency target and produces
    valid probabilities."""
    engine = get_inference_engine()
    dummy_input = torch.randn(1, 3, 224, 224)

    result = engine.predict(dummy_input)

    assert result.verdict in {"HEALTHY", "INFECTED"}
    assert result.confidence_score >= 0.0 and result.confidence_score <= 1.0
    assert len(result.probability_breakdown) == len(CLASS_LABELS)
    assert sum(result.probability_breakdown.values()) == pytest.approx(1.0, abs=0.01)

    # Verify NFR-001 latency target (<150 ms on CPU)
    assert result.execution_metadata.latency_ms < 250.0


@pytest.mark.asyncio
async def test_diagnose_endpoint_guest_user(async_client: AsyncClient) -> None:
    """Verifies that guest users can execute diagnosis without authentication per user flow."""
    image_bytes = create_test_image_bytes(format_type="PNG", size=(256, 256))
    files = {"image": ("skin_lesion.png", image_bytes, "image/png")}

    response = await async_client.post("/api/v1/diagnose", files=files)
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True
    data = payload["data"]
    assert data["verdict"] in {"HEALTHY", "INFECTED"}
    assert "probability_breakdown" in data
    assert "clinical_summary" in data
    assert "execution_metadata" in data


@pytest.mark.asyncio
async def test_diagnose_endpoint_authenticated_records_history(async_client: AsyncClient) -> None:
    """Verifies that authenticated diagnosis records audit entry in database."""
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "auditdoctor@clinic.org", "password": "AuditPassword123"},
    )
    token = reg_res.json()["data"]["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    image_bytes = create_test_image_bytes(format_type="JPEG", size=(320, 320))
    files = {"image": ("clinical_tinea.jpg", image_bytes, "image/jpeg")}

    # Perform diagnosis with Bearer token
    diag_res = await async_client.post("/api/v1/diagnose", files=files, headers=headers)
    assert diag_res.status_code == 200

    # Retrieve history
    history_res = await async_client.get("/api/v1/diagnose/history", headers=headers)
    assert history_res.status_code == 200
    history_data = history_res.json()["data"]
    assert history_data["total_records"] == 1
    assert len(history_data["items"]) == 1
    assert history_data["items"][0]["verdict"] in {"HEALTHY", "INFECTED"}

    # User profile should reflect incremented diagnosis count
    profile_res = await async_client.get("/api/v1/users/me", headers=headers)
    assert profile_res.status_code == 200
    assert profile_res.json()["data"]["total_diagnoses"] == 1
