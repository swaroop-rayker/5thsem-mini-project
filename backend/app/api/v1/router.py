"""API version 1 unified router."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, users

api_v1_router = APIRouter()
api_v1_router.include_router(health.router, tags=["Health & Diagnostics"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Security"])
api_v1_router.include_router(users.router, prefix="/users", tags=["Users & Preferences"])
