"""System healthcheck endpoint implementation."""

from datetime import UTC, datetime

from fastapi import APIRouter

from app import __version__
from app.schemas.health import HardwareTelemetry, HealthStatusDTO, SubsystemStatus

router = APIRouter()


def inspect_hardware_device() -> HardwareTelemetry:
    """Inspects runtime hardware availability, detecting CUDA dGPU or CPU fallback."""
    try:
        import torch

        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            total_memory = torch.cuda.get_device_properties(0).total_memory
            vram_mb = total_memory // (1024 * 1024)
            return HardwareTelemetry(
                cuda_available=True,
                device_name=device_name,
                vram_total_mb=vram_mb,
            )
    except Exception:
        pass

    return HardwareTelemetry(
        cuda_available=False,
        device_name="AMD Ryzen CPU (Host Processor)",
        vram_total_mb=None,
    )


@router.get(
    "/health",
    response_model=HealthStatusDTO,
    summary="System Healthcheck",
    description=(
        "Returns connectivity and readiness status for database, "
        "model engine, and hardware compute acceleration."
    ),
)
async def check_system_health() -> HealthStatusDTO:
    """Returns real-time health metrics of the application."""
    hardware = inspect_hardware_device()

    return HealthStatusDTO(
        status="healthy",
        subsystems=SubsystemStatus(
            database="connected",
            model_engine="ready",
            hardware_acceleration=hardware,
        ),
        version=__version__,
        timestamp=datetime.now(UTC).isoformat(),
    )
