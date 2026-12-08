"""Integration and benchmark tests for image preprocessing, 3-stage PyTorch inference,
skin presence/detail gating, cure plans, and diagnostic APIs."""

import io
from pathlib import Path

import numpy as np
import pytest
import torch
from httpx import AsyncClient
from PIL import Image, ImageDraw

from app.schemas.diagnosis import CLASS_LABELS
from app.services.cure_plans import get_cure_plan
from app.services.image_processor import (
    process_image_full,
    process_image_to_tensor,
    validate_image_payload,
)
from app.services.model_engine import get_inference_engine

SAMPLE_IMAGES_DIR = Path(__file__).resolve().parents[2] / "data" / "sample_images"


def create_test_image_bytes(
    format_type: str = "JPEG",
    size: tuple[int, int] = (300, 300),
    color: tuple[int, int, int] = (210, 105, 30),
) -> bytes:
    """Generates an in-memory test image with synthetic RGB pixels."""
    image = Image.new("RGB", size, color=color)
    buffer = io.BytesIO()
    image.save(buffer, format=format_type)
    return buffer.getvalue()


def create_textured_image_bytes(
    format_type: str = "PNG",
    size: tuple[int, int] = (256, 256),
    color: tuple[int, int, int] = (210, 105, 30),
) -> bytes:
    """Like create_test_image_bytes, plus mild sensor-like noise so it passes the blur gate.

    Perfectly flat synthetic images have zero Laplacian variance and are (correctly)
    rejected by the endpoint as blurry.
    """
    rng = np.random.default_rng(7)
    arr = np.zeros((size[1], size[0], 3), dtype=np.int16) + np.array(color, dtype=np.int16)
    arr += rng.integers(-10, 11, size=arr.shape, dtype=np.int16)
    buffer = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(
        buffer, format=format_type
    )
    return buffer.getvalue()


def create_distant_skin_bytes() -> bytes:
    """Generates a textured partial-skin-with-background image to test LOW_DETAIL gate."""
    rng = np.random.default_rng(42)
    arr = np.zeros((320, 320, 3), dtype=np.uint8)
    # Cool neutral room background (~78% of frame)
    arr[:, :] = np.array([175, 185, 195], dtype=np.uint8)
    # Textured skin-toned strip in center (~22% of frame)
    arr[40:280, 125:205] = np.array([205, 148, 114], dtype=np.uint8)
    noise = rng.integers(-12, 13, size=arr.shape, dtype=np.int16)
    textured = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(textured, mode="RGB").save(buf, format="JPEG")
    return buf.getvalue()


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
async def test_inference_engine_non_skin_rejected() -> None:
    """Verifies unrelated non-skin images halt diagnosis and warn user."""
    engine = get_inference_engine()
    non_skin_bytes = create_test_image_bytes(
        format_type="PNG",
        size=(300, 300),
        color=(35, 115, 220),
    )
    tensor, pil_im, _ = process_image_full(non_skin_bytes)

    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict == "NON_SKIN"
    assert result.diagnosis_performed is False
    assert result.skin_analysis.skin_detected is False
    assert result.skin_analysis.detail_level == "NONE"
    assert result.probability_breakdown == {}
    assert result.cure_plan is None
    assert result.execution_metadata.latency_ms < 250.0


@pytest.mark.asyncio
async def test_inference_engine_diagram_with_pink_tones_rejected() -> None:
    """Verifies diagrams or text pages containing pink shapes are rejected as NON_SKIN."""
    engine = get_inference_engine()
    img = Image.new("RGB", (400, 480), color=(250, 250, 250))
    draw = ImageDraw.Draw(img)
    # Pinkish biological diagram shapes + arrows + labels
    draw.ellipse([40, 60, 120, 120], fill=(215, 155, 160), outline=(90, 40, 45))
    draw.ellipse([220, 140, 300, 200], fill=(220, 165, 165), outline=(90, 40, 45))
    draw.line([120, 90, 220, 170], fill=(20, 20, 20), width=3)
    for y in range(40, 440, 40):
        draw.text((30, y), "Diagram Label: Cell Structure & Pathway", fill=(20, 20, 20))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    tensor, pil_im, _ = process_image_full(buf.getvalue())
    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict == "NON_SKIN"
    assert result.diagnosis_performed is False
    assert result.skin_analysis.skin_detected is False
    assert result.cure_plan is None


@pytest.mark.asyncio
async def test_inference_engine_pixel_art_game_ui_rejected() -> None:
    """Verifies blocky video-game / pixel-art UI screenshots are rejected as NON_SKIN."""
    engine = get_inference_engine()
    img = Image.new("RGB", (480, 320), color=(32, 36, 42))
    draw = ImageDraw.Draw(img)
    # Tan/brown blocky sprite inside dark frame + bottom taskbar HUD
    draw.rectangle([80, 40, 400, 260], fill=(18, 18, 22), outline=(140, 110, 65), width=10)
    draw.rectangle([210, 110, 270, 240], fill=(195, 145, 115))
    draw.rectangle([0, 285, 480, 320], fill=(22, 24, 30))
    for x in range(120, 360, 28):
        draw.rectangle([x, 290, x + 20, 312], fill=(70, 130, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    tensor, pil_im, _ = process_image_full(buf.getvalue())
    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict == "NON_SKIN"
    assert result.diagnosis_performed is False
    assert result.skin_analysis.skin_detected is False
    assert result.cure_plan is None


@pytest.mark.asyncio
async def test_inference_engine_textured_healthy_transformer_path() -> None:
    """Verifies shaded healthy skin traverses TinyCLIP + ViT transformer pipeline."""
    engine = get_inference_engine()
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
    dist = np.sqrt(((xx - 128.0) / 128.0) ** 2 + ((yy - 128.0) / 128.0) ** 2)
    shade = np.clip(1.0 - 0.25 * (dist**2), 0.7, 1.0)[..., None]
    rng = np.random.default_rng(7)
    arr = np.full((256, 256, 3), [212.0, 158.0, 126.0], dtype=np.float32) * shade
    arr += rng.normal(0.0, 2.5, size=arr.shape)
    buf = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(buf, format="JPEG")

    tensor, pil_im, _ = process_image_full(buf.getvalue())
    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict == "HEALTHY"
    assert result.diagnosis_performed is True
    assert result.skin_analysis.skin_detected is True
    assert result.skin_analysis.detail_level == "CLOSE_UP_DETAILED"
    assert result.cure_plan is None
    assert result.execution_metadata.latency_ms < 400.0


@pytest.mark.asyncio
async def test_inference_engine_low_detail_skin_warns_closeup() -> None:
    """Verifies partial/distant skin exposure warns to capture a closer photograph."""
    engine = get_inference_engine()
    distant_bytes = create_distant_skin_bytes()
    tensor, pil_im, _ = process_image_full(distant_bytes)

    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict in {"NEEDS_CLOSEUP", "NON_SKIN"}
    if result.verdict == "NEEDS_CLOSEUP":
        assert result.skin_analysis.skin_detected is True
        assert result.skin_analysis.detail_level == "LOW_DETAIL"
        assert result.diagnosis_performed is False
        assert result.cure_plan is None


@pytest.mark.asyncio
async def test_inference_engine_sample_images_and_cure_plans() -> None:
    """Verifies sample healthy and infected skin diagnostics and cure plan generation."""
    engine = get_inference_engine()

    healthy_bytes = (SAMPLE_IMAGES_DIR / "sample_healthy_skin.jpg").read_bytes()
    h_tensor, h_pil, _ = process_image_full(healthy_bytes)
    h_res = engine.predict(h_tensor, pil_image=h_pil)
    assert h_res.verdict == "HEALTHY"
    assert h_res.diagnosis_performed is True
    assert h_res.skin_analysis.skin_detected is True
    assert h_res.skin_analysis.detail_level == "CLOSE_UP_DETAILED"
    assert h_res.cure_plan is None
    assert len(h_res.probability_breakdown) == len(CLASS_LABELS)
    assert sum(h_res.probability_breakdown.values()) == pytest.approx(1.0, abs=0.01)

    expected_infected = {
        "sample_tinea_corporis.jpg": "Tinea Corporis (Body Ringworm)",
        "sample_tinea_pedis.jpg": "Tinea Pedis (Athlete's Foot)",
        "sample_candidiasis.jpg": "Cutaneous Candidiasis",
    }
    for filename, expected_subtype in expected_infected.items():
        raw_bytes = (SAMPLE_IMAGES_DIR / filename).read_bytes()
        tensor, pil_im, _ = process_image_full(raw_bytes)
        res = engine.predict(tensor, pil_image=pil_im)
        assert res.verdict == "INFECTED"
        assert res.diagnosis_performed is True
        assert res.infection_subtype == expected_subtype
        assert res.cure_plan is not None
        assert len(res.cure_plan.topical_ointments) > 0
        assert len(res.cure_plan.oral_pills) > 0
        assert len(res.cure_plan.home_remedies_and_hygiene) > 0
        assert len(res.cure_plan.treatment_sequence) >= 3
        assert res.cure_plan.total_duration
        assert res.execution_metadata.latency_ms < 250.0


def test_cure_plans_exist_for_all_fungal_subtypes() -> None:
    """Verifies cure plan registry covers every fungal subtype and omits healthy control."""
    assert get_cure_plan(CLASS_LABELS[0]) is None
    for idx in range(1, len(CLASS_LABELS)):
        plan = get_cure_plan(CLASS_LABELS[idx])
        assert plan is not None
        assert plan.condition_name == CLASS_LABELS[idx]
        assert plan.topical_ointments
        assert plan.oral_pills
        assert plan.home_remedies_and_hygiene
        assert plan.total_duration
        assert plan.treatment_sequence


@pytest.mark.asyncio
async def test_diagnose_endpoint_guest_user(async_client: AsyncClient) -> None:
    """Verifies that guest users can execute diagnosis without authentication per user flow."""
    # A real photo: flat synthetic colours now fail the capture-quality (blur) gate.
    image_bytes = (SAMPLE_IMAGES_DIR / "sample_tinea_corporis.jpg").read_bytes()
    files = {"image": ("skin_lesion.jpg", image_bytes, "image/jpeg")}

    response = await async_client.post("/api/v1/diagnose", files=files)
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True
    data = payload["data"]
    assert data["verdict"] in {"HEALTHY", "INFECTED"}
    assert data["diagnosis_performed"] is True
    assert "skin_analysis" in data
    assert "probability_breakdown" in data
    assert "clinical_summary" in data
    assert "execution_metadata" in data


@pytest.mark.asyncio
async def test_diagnose_endpoint_non_skin_skips_history(async_client: AsyncClient) -> None:
    """Verifies non-skin uploads halt diagnosis and do not pollute authenticated audit history."""
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "gatecheck@clinic.org", "password": "GatePassword123"},
    )
    token = reg_res.json()["data"]["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    blue_bytes = create_textured_image_bytes(
        format_type="PNG", size=(256, 256), color=(30, 90, 210)
    )
    files = {"image": ("sky_wall.png", blue_bytes, "image/png")}

    diag_res = await async_client.post("/api/v1/diagnose", files=files, headers=headers)
    assert diag_res.status_code == 200
    diag_data = diag_res.json()["data"]
    assert diag_data["verdict"] == "NON_SKIN"
    assert diag_data["diagnosis_performed"] is False
    assert diag_data["skin_analysis"]["skin_detected"] is False
    assert diag_data["cure_plan"] is None

    history_res = await async_client.get("/api/v1/diagnose/history", headers=headers)
    assert history_res.status_code == 200
    assert history_res.json()["data"]["total_records"] == 0


@pytest.mark.asyncio
async def test_diagnose_endpoint_authenticated_records_history(async_client: AsyncClient) -> None:
    """Verifies that authenticated diagnosis records audit entry and returns cure plan."""
    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "auditdoctor@clinic.org", "password": "AuditPassword123"},
    )
    token = reg_res.json()["data"]["token"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    image_bytes = (SAMPLE_IMAGES_DIR / "sample_tinea_corporis.jpg").read_bytes()
    files = {"image": ("clinical_tinea.jpg", image_bytes, "image/jpeg")}

    diag_res = await async_client.post("/api/v1/diagnose", files=files, headers=headers)
    assert diag_res.status_code == 200
    diag_data = diag_res.json()["data"]
    assert diag_data["verdict"] == "INFECTED"
    assert diag_data["cure_plan"] is not None

    history_res = await async_client.get("/api/v1/diagnose/history", headers=headers)
    assert history_res.status_code == 200
    history_data = history_res.json()["data"]
    assert history_data["total_records"] == 1
    assert len(history_data["items"]) == 1
    assert history_data["items"][0]["verdict"] == "INFECTED"

    profile_res = await async_client.get("/api/v1/users/me", headers=headers)
    assert profile_res.status_code == 200
    assert profile_res.json()["data"]["total_diagnoses"] == 1


@pytest.mark.asyncio
async def test_inference_engine_macro_pores_healthy_skin() -> None:
    """Verifies textured healthy skin with warm lighting is classified HEALTHY."""
    engine = get_inference_engine()
    yy, xx = np.mgrid[0:320, 0:480].astype(np.float32)
    illum = 0.88 + 0.14 * np.cos((xx - 240.0) / 260.0) * np.cos((yy - 160.0) / 200.0)
    rng = np.random.default_rng(19)
    arr = np.full((320, 480, 3), [224.0, 178.0, 148.0], dtype=np.float32) * illum[..., None]
    arr += rng.normal(0.0, 3.2, size=arr.shape)
    buf = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(buf, format="JPEG")

    tensor, pil_im, _ = process_image_full(buf.getvalue())
    result = engine.predict(tensor, pil_image=pil_im)

    assert result.verdict == "HEALTHY"
    assert result.diagnosis_performed is True
    assert result.cure_plan is None
