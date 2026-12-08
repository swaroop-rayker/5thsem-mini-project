"""Diagnosis API endpoints: image inference and diagnostic audit history."""

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.core.envelopes import ResponseEnvelope
from app.core.security import decode_access_token
from app.models.diagnosis import Diagnosis
from app.models.user import User
from app.schemas.diagnosis import (
    ClearHistoryResponseData,
    DiagnosisHistoryItemDTO,
    DiagnosisHistoryResponseData,
    DiagnosticResultDTO,
    PatientNotesDTO,
)
from app.services.image_processor import (
    enforce_image_quality,
    process_image_full,
    validate_image_payload,
)
from app.services.medlineplus import enrich_cure_plan
from app.services.model_engine import get_inference_engine
from app.services.patient_notes import apply_patient_notes

router = APIRouter()


async def get_optional_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db_session),
) -> User | None:
    """Extracts authenticated user if Bearer token is provided, without enforcing authentication."""
    if not authorization:
        return None

    try:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            payload = decode_access_token(parts[1])
            user_id = payload.get("sub")
            if user_id:
                stmt = select(User).where(User.id == user_id, User.is_active.is_(True))
                result = await db.execute(stmt)
                return result.scalar_one_or_none()
    except Exception:
        return None

    return None


@router.post(
    "",
    response_model=ResponseEnvelope[DiagnosticResultDTO],
    status_code=status.HTTP_200_OK,
    summary="Run Skin Fungal Infection Diagnosis",
    description=(
        "Processes dermatological skin photograph, runs deep learning inference, "
        "and returns diagnostic verdict."
    ),
)
async def diagnose_skin_image(
    image: UploadFile = File(..., description="Dermatological skin image file (JPEG, PNG, WebP)"),
    pregnant_or_breastfeeding: bool = Form(default=False),
    liver_disease: bool = Form(default=False),
    diabetes: bool = Form(default=False),
    child_under_12: bool = Form(default=False),
    other_medication: bool = Form(default=False),
    override_quality: bool = Form(
        default=False,
        description="Screen despite photo-quality warnings (small, dark, washed out, blurry)",
    ),
    optional_user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[DiagnosticResultDTO]:
    """Ingests image, validates dimensions, executes forward pass, and records audit log."""
    raw_bytes = await image.read()

    # Validate file size and MIME format per F2.AC2 & F2.AC3
    validate_image_payload(raw_bytes, image.content_type)

    # Process image through EXIF transposition and ImageNet normalization per F3.AC1
    tensor, pil_image, _ = process_image_full(raw_bytes)

    # Reject photos that are too small, dark, washed out or blurry (same thresholds as the UI).
    # override_quality lets the user knowingly screen it anyway; warnings are disclosed.
    _, overridden = enforce_image_quality(pil_image, allow_override=override_quality)

    # Execute 3-stage skin validation and deep learning forward pass per F3.AC2–F3.AC4
    engine = get_inference_engine()
    result = engine.predict(tensor, pil_image=pil_image)
    result.quality_warnings = [str(issue["code"]) for issue in overridden]

    # Attach live MedlinePlus patient-education summary (falls back silently when offline)
    if result.cure_plan is not None:
        result.cure_plan = await enrich_cure_plan(result.cure_plan)
        # Point at existing plan warnings relevant to the patient's notes (rule-based only)
        notes = PatientNotesDTO(
            pregnant_or_breastfeeding=pregnant_or_breastfeeding,
            liver_disease=liver_disease,
            diabetes=diabetes,
            child_under_12=child_under_12,
            other_medication=other_medication,
        )
        result.cure_plan = apply_patient_notes(result.cure_plan, notes)

    # Persist clinical audit history only when skin diagnosis actually executed (DATA-001)
    if optional_user and result.diagnosis_performed:
        filename = image.filename or "skin_sample.jpg"
        record = Diagnosis(
            id=result.diagnosis_id,
            user_id=optional_user.id,
            image_filename=filename,
            verdict=result.verdict,
            infection_subtype=result.infection_subtype,
            confidence_score=result.confidence_score,
            probability_breakdown=result.probability_breakdown,
            inference_latency_ms=result.execution_metadata.latency_ms,
            device_used=result.execution_metadata.device,
        )
        db.add(record)
        await db.flush()

    return ResponseEnvelope[DiagnosticResultDTO](data=result)


@router.get(
    "/history",
    response_model=ResponseEnvelope[DiagnosisHistoryResponseData],
    summary="Retrieve Diagnosis History",
    description="Returns paginated audit records for authenticated user.",
)
async def get_diagnosis_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[DiagnosisHistoryResponseData]:
    """Retrieves paginated diagnosis history ordered by most recent."""
    count_stmt = select(func.count(Diagnosis.id)).where(Diagnosis.user_id == current_user.id)
    total = (await db.execute(count_stmt)).scalar_one() or 0

    query = (
        select(Diagnosis)
        .where(Diagnosis.user_id == current_user.id)
        .order_by(Diagnosis.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    records = (await db.execute(query)).scalars().all()

    items = [
        DiagnosisHistoryItemDTO(
            id=rec.id,
            verdict=rec.verdict,
            infection_subtype=rec.infection_subtype,
            confidence_score=rec.confidence_score,
            created_at=rec.created_at.isoformat(),
        )
        for rec in records
    ]

    data = DiagnosisHistoryResponseData(total_records=total, items=items)
    return ResponseEnvelope[DiagnosisHistoryResponseData](data=data)


@router.delete(
    "/history",
    response_model=ResponseEnvelope[ClearHistoryResponseData],
    summary="Clear Diagnosis History",
    description="Permanently deletes every audit record of the authenticated user (not undoable).",
)
async def clear_diagnosis_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[ClearHistoryResponseData]:
    """Deletes only the caller's own diagnoses and reports how many were removed."""
    result = await db.execute(delete(Diagnosis).where(Diagnosis.user_id == current_user.id))
    await db.flush()
    deleted = int(getattr(result, "rowcount", 0) or 0)
    return ResponseEnvelope[ClearHistoryResponseData](
        data=ClearHistoryResponseData(deleted_records=deleted)
    )
