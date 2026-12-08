"""FastAPI application entry point for ProfitPilot AI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.ai import router as ai_router
from app.api.analytics import router as analytics_router
from app.api.datasets import router as datasets_router
from app.api.health import router as health_router
from app.api.ml import router as ml_router
from app.core.config import get_settings
from app.core.database import init_db
from app.core.groq_client import GroqClientError
from app.schemas.health import RootInfoResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize application database tables on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.api_version,
        description="AI-Powered Business Growth and Decision Intelligence Platform",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(GroqClientError)
    async def groq_error_handler(
        request: Request, exc: GroqClientError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "type": "groq_error",
                    "message": exc.message,
                    "path": request.url.path,
                }
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "error": {
                    "type": "http_error",
                    "status": exc.status_code,
                    "message": str(exc.detail),
                    "path": request.url.path,
                },
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": exc.errors(),
                "error": {
                    "type": "validation_error",
                    "status": 422,
                    "message": "Request validation failed.",
                    "path": request.url.path,
                },
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled backend exception on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "error": {
                    "type": "internal_server_error",
                    "status": 500,
                    "message": "An unexpected internal server error occurred.",
                    "path": request.url.path,
                },
            },
        )

    @app.get("/", response_model=RootInfoResponse, tags=["Root"])
    @app.get("/api", response_model=RootInfoResponse, tags=["Root"])
    def read_root() -> RootInfoResponse:
        """Return basic ProfitPilot AI backend metadata."""
        return RootInfoResponse(
            name=settings.app_name,
            version=settings.api_version,
            environment=settings.app_env,
            status="running",
            docs_url="/docs",
            health_url="/api/health",
        )

    app.include_router(health_router)
    app.include_router(datasets_router)
    app.include_router(analytics_router)
    app.include_router(ml_router)
    app.include_router(ai_router)

    return app


app = create_app()
