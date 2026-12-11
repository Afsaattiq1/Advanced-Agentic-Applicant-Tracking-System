from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import (
    admin_privacy,
    approvals,
    auth,
    candidates,
    dashboard,
    evaluation,
    jobs,
    models_api,
    rankings,
    resumes,
)
from backend.app.core.config import get_settings
from backend.app.core.errors import AppError, app_error_handler, http_exception_handler
from backend.app.database.session import SessionLocal, init_db
from backend.app.middleware.request_context import RequestContextMiddleware
from model_registry.registry import sync_model_registry


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        sync_model_registry(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        openapi_version="3.1.0",
        description=(
            "Advanced Agentic Applicant Tracking System (ATS). "
            "Retrieve broadly. Rank carefully. Explain with evidence. "
            "Keep consequential decisions with an authenticated human."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)

    prefix = settings.API_V1_PREFIX
    app.include_router(auth.router, prefix=prefix)
    app.include_router(models_api.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(jobs.router, prefix=prefix)
    app.include_router(resumes.router, prefix=prefix)
    app.include_router(rankings.router, prefix=prefix)
    app.include_router(candidates.router, prefix=prefix)
    app.include_router(approvals.router, prefix=prefix)
    app.include_router(admin_privacy.router, prefix=prefix)
    app.include_router(evaluation.router, prefix=prefix)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": settings.APP_NAME}

    return app


app = create_app()
