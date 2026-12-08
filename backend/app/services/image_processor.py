"""Image processing, EXIF orientation correction, and tensor transformation pipeline."""

import io
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import torch
import torchvision.transforms as transforms
from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError

settings = get_settings()

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

# Standard ImageNet normalization parameters expected by pre-trained vision backbones
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# Pre-compiled tensor transformation pipeline
_transform_pipeline = transforms.Compose(
    [
        transforms.Resize((224, 224), interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ]
)


def validate_image_payload(
    raw_bytes: bytes,
    content_type: str | None,
) -> None:
    """Validates file size limit and MIME type adhering to F2.AC2 & F2.AC3."""
    if len(raw_bytes) > settings.MAX_IMAGE_SIZE_BYTES:
        max_mb = settings.MAX_IMAGE_SIZE_BYTES // (1024 * 1024)
        raise ValidationAppError(
            message=f"Uploaded image exceeds maximum allowable limit of {max_mb} MB.",
            code="IMAGE_TOO_LARGE",
            details={
                "size_bytes": len(raw_bytes),
                "max_size_bytes": settings.MAX_IMAGE_SIZE_BYTES,
            },
        )

    if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
        raise ValidationAppError(
            message=(
                f"Unsupported image format '{content_type}'. Allowed: {list(ALLOWED_MIME_TYPES)}"
            ),
            code="IMAGE_UNSUPPORTED_TYPE",
            details={"received_type": content_type, "allowed": list(ALLOWED_MIME_TYPES)},
        )


def _decode_oriented_rgb(raw_bytes: bytes) -> Image.Image:
    """Decodes image bytes, applies EXIF orientation transposition, and enforces RGB mode."""
    buffer = io.BytesIO(raw_bytes)
    raw_image = Image.open(buffer)
    oriented_image = ImageOps.exif_transpose(raw_image)
    return oriented_image.convert("RGB") if oriented_image.mode != "RGB" else oriented_image


# --- Capture-quality gate (mirrored in frontend/src/utils/imageQuality.ts) --------------------
# Calibrated on data/sample_images: sharp photos score 56-218 Laplacian variance at 512 px,
# a 2 px Gaussian blur drops them to <= 1.2; 25% brightness gives a mean of ~40 and 2.2x
# over-exposure ~245-255.
MIN_IMAGE_SIDE_PX = 224
QUALITY_ANALYSIS_MAX_SIDE = 512
BLUR_MIN_LAPLACIAN_VARIANCE = 10.0
BRIGHTNESS_MIN = 45.0
BRIGHTNESS_MAX = 235.0


@dataclass(frozen=True)
class QualityMetrics:
    """Capture-quality measurements of an uploaded photo."""

    width: int
    height: int
    laplacian_variance: float
    mean_brightness: float


def measure_image_quality(image: Image.Image) -> QualityMetrics:
    """Measures resolution, sharpness (Laplacian variance) and mean brightness.

    The analysis runs on a copy downscaled so its longest side is at most 512 px, the same
    as the browser check, so both sides compute comparable numbers.
    """
    width, height = image.size
    scale = min(1.0, QUALITY_ANALYSIS_MAX_SIDE / max(width, height))
    small = image.convert("RGB").resize(
        (max(3, round(width * scale)), max(3, round(height * scale))),
        Image.Resampling.BILINEAR,
    )
    gray = np.asarray(small.convert("L"), dtype=np.float64)
    laplacian = (
        gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:] - 4.0 * gray[1:-1, 1:-1]
    )
    return QualityMetrics(
        width=width,
        height=height,
        laplacian_variance=round(float(laplacian.var()), 2),
        mean_brightness=round(float(gray.mean()), 2),
    )


def image_quality_issues(metrics: QualityMetrics) -> list[dict[str, Any]]:
    """Lists every failed check, most fundamental first, each with a retake hint."""
    issues: list[dict[str, Any]] = []
    shortest = min(metrics.width, metrics.height)
    if shortest < MIN_IMAGE_SIDE_PX:
        issues.append(
            {
                "code": "IMAGE_RESOLUTION_TOO_LOW",
                "message": (
                    f"The photo is only {metrics.width}x{metrics.height} px. Retake it at full "
                    f"camera resolution (at least {MIN_IMAGE_SIDE_PX} px on the shortest side)."
                ),
                "value": shortest,
                "threshold": MIN_IMAGE_SIDE_PX,
            }
        )
    if metrics.mean_brightness < BRIGHTNESS_MIN:
        issues.append(
            {
                "code": "IMAGE_TOO_DARK",
                "message": "The photo is too dark. Retake it in daylight or under brighter light.",
                "value": metrics.mean_brightness,
                "threshold": BRIGHTNESS_MIN,
            }
        )
    elif metrics.mean_brightness > BRIGHTNESS_MAX:
        issues.append(
            {
                "code": "IMAGE_OVEREXPOSED",
                "message": (
                    "The photo is washed out. Retake it without direct flash or sun glare."
                ),
                "value": metrics.mean_brightness,
                "threshold": BRIGHTNESS_MAX,
            }
        )
    if metrics.laplacian_variance < BLUR_MIN_LAPLACIAN_VARIANCE:
        issues.append(
            {
                "code": "IMAGE_TOO_BLURRY",
                "message": (
                    "The photo looks blurry. Hold the camera steady 10-15 cm from the skin and "
                    "tap the screen to focus before taking it."
                ),
                "value": metrics.laplacian_variance,
                "threshold": BLUR_MIN_LAPLACIAN_VARIANCE,
            }
        )
    return issues


class ImageQualityError(ValidationAppError):
    """Raised when a photo is too small, dark, washed out or blurry to screen reliably."""

    def __init__(self, metrics: QualityMetrics, issues: list[dict[str, Any]]) -> None:
        super().__init__(
            message=str(issues[0]["message"]),
            code=str(issues[0]["code"]),
            details={"issues": issues, "metrics": asdict(metrics)},
        )


# Warnings the user may knowingly override ("Run screening anyway"); every overridden
# warning is disclosed on the result in quality_warnings.
OVERRIDABLE_QUALITY_CODES = frozenset(
    {"IMAGE_RESOLUTION_TOO_LOW", "IMAGE_TOO_DARK", "IMAGE_OVEREXPOSED", "IMAGE_TOO_BLURRY"}
)


def enforce_image_quality(
    image: Image.Image, allow_override: bool = False
) -> tuple[QualityMetrics, list[dict[str, Any]]]:
    """Raises ImageQualityError (422) if the photo fails a capture-quality check.

    With allow_override=True, overridable issues (currently all of them) don't raise;
    they are returned so the result can disclose them.
    """
    metrics = measure_image_quality(image)
    issues = image_quality_issues(metrics)
    blocking = (
        [i for i in issues if i["code"] not in OVERRIDABLE_QUALITY_CODES]
        if allow_override
        else issues
    )
    if blocking:
        raise ImageQualityError(metrics, issues)
    return metrics, issues


def process_image_full(raw_bytes: bytes) -> tuple[torch.Tensor, Image.Image, tuple[int, int]]:
    """Decodes bytes to EXIF-corrected RGB Image and normalized [1, 3, 224, 224] tensor."""
    try:
        rgb_image = _decode_oriented_rgb(raw_bytes)
        original_dimensions: tuple[int, int] = rgb_image.size
        tensor: torch.Tensor = _transform_pipeline(rgb_image)
        batched_tensor = tensor.unsqueeze(0)
        return batched_tensor, rgb_image, original_dimensions
    except ValidationAppError:
        raise
    except Exception as exc:
        raise ValidationAppError(
            message="The uploaded file contains corrupted or unreadable image data.",
            code="IMAGE_CORRUPTED",
            details={"error_detail": str(exc)},
        ) from exc


def process_image_to_tensor(raw_bytes: bytes) -> tuple[torch.Tensor, tuple[int, int]]:
    """Decodes image bytes, fixes orientation, resizes to 224x224, and normalizes into tensor."""
    batched_tensor, _, original_dimensions = process_image_full(raw_bytes)
    return batched_tensor, original_dimensions


def tensor_to_pil_rgb(input_tensor: torch.Tensor) -> Image.Image:
    """Reconstructs an RGB PIL Image from an ImageNet-normalized [1, 3, H, W] tensor."""
    mean = torch.tensor(IMAGENET_MEAN, device=input_tensor.device).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=input_tensor.device).view(1, 3, 1, 1)
    rgb = (input_tensor * std + mean).clamp(0.0, 1.0)[0]
    uint8_arr = (rgb.permute(1, 2, 0).detach().cpu() * 255.0).round().to(torch.uint8).numpy()
    return Image.fromarray(uint8_arr, mode="RGB")
