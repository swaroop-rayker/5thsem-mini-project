"""Diagnosis audit trail ORM model."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Diagnosis(Base):
    """Diagnosis audit record adhering to DATA-001 specification."""

    __tablename__ = "diagnoses"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    verdict: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    infection_subtype: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    confidence_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    probability_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )
    inference_latency_ms: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
    device_used: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        index=True,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="diagnoses",
    )
