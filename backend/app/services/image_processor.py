"""Image processing, EXIF orientation correction, and tensor transformation pipeline."""

import io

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


def process_image_to_tensor(raw_bytes: bytes) -> tuple[torch.Tensor, tuple[int, int]]:
    """Decodes image bytes, fixes orientation, resizes to 224x224, and normalizes into tensor."""
    try:
        buffer = io.BytesIO(raw_bytes)
        raw_image = Image.open(buffer)

        # Correct orientation based on mobile camera EXIF metadata (resolves ERR-0002)
        oriented_image = ImageOps.exif_transpose(raw_image)

        # Force conversion to 3-channel RGB (handles RGBA, grayscale, paletted)
        if oriented_image.mode != "RGB":
            rgb_image = oriented_image.convert("RGB")
        else:
            rgb_image = oriented_image

        original_dimensions: tuple[int, int] = rgb_image.size

        # Apply transformation pipeline and add batch dimension [1, 3, 224, 224]
        tensor = _transform_pipeline(rgb_image)
        batched_tensor: torch.Tensor = tensor.unsqueeze(0)

        return batched_tensor, original_dimensions
    except ValidationAppError:
        raise
    except Exception as exc:
        raise ValidationAppError(
            message="The uploaded file contains corrupted or unreadable image data.",
            code="IMAGE_CORRUPTED",
            details={"error_detail": str(exc)},
        ) from exc
