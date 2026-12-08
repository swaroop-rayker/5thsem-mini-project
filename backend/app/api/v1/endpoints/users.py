"""User profile and workspace preference endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.core.envelopes import ResponseEnvelope
from app.core.exceptions import ValidationAppError
from app.core.password_policy import password_problems
from app.core.security import hash_password, verify_password
from app.models.diagnosis import Diagnosis
from app.models.preference import UserPreference
from app.models.user import User
from app.schemas.auth import MessageResponseData
from app.schemas.user import (
    PasswordChangeRequest,
    UserPreferenceDTO,
    UserPreferenceUpdateRequest,
    UserProfileDTO,
)

router = APIRouter()


@router.get(
    "/me",
    response_model=ResponseEnvelope[UserProfileDTO],
    summary="Get Current User Profile",
    description="Returns authenticated user profile and diagnosis count per F5.AC1.",
)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[UserProfileDTO]:
    """Fetches profile information and historical diagnosis statistics."""
    stmt_count = select(func.count(Diagnosis.id)).where(Diagnosis.user_id == current_user.id)
    count = (await db.execute(stmt_count)).scalar_one() or 0

    data = UserProfileDTO(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_verified=current_user.is_verified,
        total_diagnoses=count,
        created_at=current_user.created_at.isoformat(),
    )
    return ResponseEnvelope[UserProfileDTO](data=data)


@router.put(
    "/me/password",
    response_model=ResponseEnvelope[MessageResponseData],
    summary="Change Account Password",
    description="Updates user password after verifying current credentials per F5.AC2.",
)
async def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[MessageResponseData]:
    """Verifies existing password and updates to new Argon2id hash."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise ValidationAppError(
            message="The current password entered is incorrect.",
            code="AUTH_CURRENT_PASSWORD_INCORRECT",
        )

    problems = password_problems(payload.new_password, email=current_user.email)
    if problems:
        raise ValidationAppError(message=problems[0], code="AUTH_WEAK_PASSWORD")

    current_user.password_hash = hash_password(payload.new_password)
    current_user.updated_at = datetime.now(UTC)
    await db.flush()

    data = MessageResponseData(message="Password successfully updated.")
    return ResponseEnvelope[MessageResponseData](data=data)


@router.get(
    "/me/preferences",
    response_model=ResponseEnvelope[UserPreferenceDTO],
    summary="Get User Preferences",
    description="Returns current UI appearance theme preferences.",
)
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[UserPreferenceDTO]:
    """Retrieves user workspace theme preferences."""
    stmt = select(UserPreference).where(UserPreference.user_id == current_user.id)
    pref = (await db.execute(stmt)).scalar_one_or_none()

    if not pref:
        pref = UserPreference(user_id=current_user.id, theme="dark")
        db.add(pref)
        await db.flush()

    data = UserPreferenceDTO(
        theme=pref.theme,
        updated_at=pref.updated_at.isoformat(),
    )
    return ResponseEnvelope[UserPreferenceDTO](data=data)


@router.put(
    "/me/preferences",
    response_model=ResponseEnvelope[UserPreferenceDTO],
    summary="Update User Preferences",
    description="Updates theme settings (dark, light, high-contrast) per F5.AC3.",
)
async def update_preferences(
    payload: UserPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
) -> ResponseEnvelope[UserPreferenceDTO]:
    """Updates appearance theme and persists to database."""
    stmt = select(UserPreference).where(UserPreference.user_id == current_user.id)
    pref = (await db.execute(stmt)).scalar_one_or_none()

    if not pref:
        pref = UserPreference(user_id=current_user.id, theme=payload.theme)
        db.add(pref)
    else:
        pref.theme = payload.theme
        pref.updated_at = datetime.now(UTC)

    await db.flush()

    data = UserPreferenceDTO(
        theme=pref.theme,
        updated_at=pref.updated_at.isoformat(),
    )
    return ResponseEnvelope[UserPreferenceDTO](data=data)
