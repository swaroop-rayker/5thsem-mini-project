"""Capture-quality gate: resolution, brightness and blur, before any inference runs."""

import io
from pathlib import Path

import numpy as np
import pytest
from httpx import AsyncClient
from PIL import Image, ImageEnhance, ImageFilter

from app.services.image_processor import (
    BLUR_MIN_LAPLACIAN_VARIANCE,
    BRIGHTNESS_MAX,
    BRIGHTNESS_MIN,
    MIN_IMAGE_SIDE_PX,
    image_quality_issues,
    measure_image_quality,
)

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "sample_images"
REAL_PHOTOS = ["sample_candidiasis.jpg", "sample_tinea_corporis.jpg", "sample_tinea_pedis.jpg"]


def _textured(size=(300, 300), color=(200, 150, 130), noise=10, seed=1) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.full((size[1], size[0], 3), color, dtype=np.int16)
    arr += rng.integers(-noise, noise + 1, size=arr.shape, dtype=np.int16)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def _jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def _codes(img: Image.Image) -> list[str]:
    return [i["code"] for i in image_quality_issues(measure_image_quality(img))]


@pytest.mark.parametrize("name", REAL_PHOTOS)
def test_real_sample_photos_pass(name: str) -> None:
    assert _codes(Image.open(SAMPLES / name).convert("RGB")) == []


@pytest.mark.parametrize("name", REAL_PHOTOS)
def test_blurred_dark_and_washed_out_copies_fail(name: str) -> None:
    img = Image.open(SAMPLES / name).convert("RGB")
    assert "IMAGE_TOO_BLURRY" in _codes(img.filter(ImageFilter.GaussianBlur(2)))
    assert "IMAGE_TOO_DARK" in _codes(ImageEnhance.Brightness(img).enhance(0.25))
    assert "IMAGE_OVEREXPOSED" in _codes(ImageEnhance.Brightness(img).enhance(2.2))


def test_small_image_fails_resolution() -> None:
    codes = _codes(_textured(size=(200, 400)))
    assert codes == ["IMAGE_RESOLUTION_TOO_LOW"]


def test_metrics_are_comparable_across_resolutions() -> None:
    """Analysis downscales to 512 px, so a 2000 px photo scores like its 512 px version."""
    big = _textured(size=(2000, 1500), noise=40)
    small = big.resize((512, 384), Image.Resampling.BILINEAR)
    big_m, small_m = measure_image_quality(big), measure_image_quality(small)
    assert abs(big_m.mean_brightness - small_m.mean_brightness) < 1
    assert big_m.laplacian_variance == pytest.approx(small_m.laplacian_variance, rel=0.05)


def test_thresholds_are_the_documented_values() -> None:
    # Mirrored in frontend/src/utils/imageQuality.ts; change both together.
    assert (MIN_IMAGE_SIDE_PX, BRIGHTNESS_MIN, BRIGHTNESS_MAX, BLUR_MIN_LAPLACIAN_VARIANCE) == (
        224,
        45.0,
        235.0,
        10.0,
    )


@pytest.mark.asyncio
async def test_override_screens_washed_out_or_blurry_photo_and_discloses_it(
    async_client: AsyncClient,
) -> None:
    photo = Image.open(SAMPLES / "sample_tinea_corporis.jpg").convert("RGB")
    blurred = _jpeg(photo.filter(ImageFilter.GaussianBlur(3)))
    files = {"image": ("photo.jpg", blurred, "image/jpeg")}

    refused = await async_client.post("/api/v1/diagnose", files=files)
    assert refused.status_code == 422

    res = await async_client.post(
        "/api/v1/diagnose", files=files, data={"override_quality": "true"}
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["quality_warnings"] == ["IMAGE_TOO_BLURRY"]


@pytest.mark.asyncio
async def test_override_also_covers_low_resolution(async_client: AsyncClient) -> None:
    small = Image.open(SAMPLES / "sample_tinea_corporis.jpg").convert("RGB").resize((160, 160))
    files = {"image": ("tiny.jpg", _jpeg(small), "image/jpeg")}

    refused = await async_client.post("/api/v1/diagnose", files=files)
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "IMAGE_RESOLUTION_TOO_LOW"

    res = await async_client.post(
        "/api/v1/diagnose", files=files, data={"override_quality": "true"}
    )
    assert res.status_code == 200, res.text
    assert "IMAGE_RESOLUTION_TOO_LOW" in res.json()["data"]["quality_warnings"]


@pytest.mark.asyncio
async def test_good_photo_has_no_quality_warnings(async_client: AsyncClient) -> None:
    good = (SAMPLES / "sample_tinea_corporis.jpg").read_bytes()
    res = await async_client.post(
        "/api/v1/diagnose", files={"image": ("photo.jpg", good, "image/jpeg")}
    )
    assert res.status_code == 200
    assert res.json()["data"]["quality_warnings"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("image", "code"),
    [
        (_textured(size=(160, 160)), "IMAGE_RESOLUTION_TOO_LOW"),
        (_textured(color=(20, 15, 12)), "IMAGE_TOO_DARK"),
        (_textured(color=(250, 248, 246), noise=3), "IMAGE_OVEREXPOSED"),
        (Image.new("RGB", (300, 300), (200, 150, 130)), "IMAGE_TOO_BLURRY"),
    ],
    ids=["small", "dark", "washed-out", "flat-blurry"],
)
async def test_endpoint_rejects_poor_photos_with_typed_error(
    async_client: AsyncClient, image: Image.Image, code: str
) -> None:
    files = {"image": ("photo.jpg", _jpeg(image), "image/jpeg")}
    res = await async_client.post("/api/v1/diagnose", files=files)

    assert res.status_code == 422
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == code
    issues = body["error"]["details"]["issues"]
    assert issues[0]["code"] == code and issues[0]["message"]
    assert {"width", "height", "laplacian_variance", "mean_brightness"} <= set(
        body["error"]["details"]["metrics"]
    )
