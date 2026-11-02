"""Schemas for system healthcheck and diagnostic telemetry."""

from pydantic import BaseModel, Field


class HardwareTelemetry(BaseModel):
    """Telemetry report describing active hardware compute device."""

    cuda_available: bool
    device_name: str
    vram_total_mb: int | None = None


class SubsystemStatus(BaseModel):
    """Health breakdown for internal system components."""

    database: str
    model_engine: str
    hardware_acceleration: HardwareTelemetry


class HealthStatusDTO(BaseModel):
    """Full payload returned by the health monitoring endpoint."""

    status: str = Field(default="healthy")
    subsystems: SubsystemStatus
    version: str
    timestamp: str
