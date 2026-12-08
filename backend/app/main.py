"""Main FastAPI application entrypoint for Skin Fungal Detection System."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import init_db
from app.core.envelopes import current_utc_iso
from app.core.exceptions import AppError

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application startup and shutdown hooks."""
    # Initialize relational database tables on startup
    await init_db()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=__version__,
    description="Automated clinical screening of human skin fungal infections using deep learning.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan,
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def handle_application_error(request: Request, exc: AppError) -> JSONResponse:
    """Interceptors for all domain exceptions deriving from AppError."""
    payload: dict[str, Any] = {
        "success": False,
        "error": {
            "code": exc.code,
            "message": exc.message,
            "details": exc.details,
            "timestamp": current_utc_iso(),
        },
    }
    headers: dict[str, str] = {}
    retry_after = exc.details.get("retry_after_seconds")
    if exc.status_code == 429 and retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return JSONResponse(status_code=exc.status_code, content=payload, headers=headers or None)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Standardizes Pydantic input validation failures into canonical error envelope."""
    errors_list = exc.errors()
    simplified_details = {
        ".".join(str(loc) for loc in err.get("loc", [])): err.get("msg") for err in errors_list
    }
    payload: dict[str, Any] = {
        "success": False,
        "error": {
            "code": "REQUEST_VALIDATION_ERROR",
            "message": "The request body or query parameter structure is invalid.",
            "details": simplified_details,
            "timestamp": current_utc_iso(),
        },
    }
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=payload)


@app.exception_handler(Exception)
async def handle_generic_exception(request: Request, exc: Exception) -> JSONResponse:
    """Catches unhandled internal exceptions to prevent raw stack trace leakage."""
    payload: dict[str, Any] = {
        "success": False,
        "error": {
            "code": "INTERNAL_UNEXPECTED_ERROR",
            "message": "An unexpected error occurred during processing.",
            "details": {"exception_type": type(exc).__name__},
            "timestamp": current_utc_iso(),
        },
    }
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=payload)


# Include API Routers
app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["System Root"])
async def root() -> dict[str, str]:
    """Root status greeting."""
    return {
        "project": settings.PROJECT_NAME,
        "version": __version__,
        "documentation": "/docs",
        "health": f"{settings.API_V1_PREFIX}/health",
    }
