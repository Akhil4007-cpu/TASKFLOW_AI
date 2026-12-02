"""FastAPI application factory for TASKFLOW AI."""
from __future__ import annotations

import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import appointments, auth, customers, misc, tasks
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import init_db


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title="TASKFLOW AI",
        version="1.0.0",
        description="AI-Powered Business Operations SaaS (MVP)",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response

    register_exception_handlers(app)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "env": settings.app_env}

    @app.get("/ready", tags=["system"])
    def ready():
        return {"status": "ready"}

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(auth.workspaces_router, prefix="/api/v1")
    app.include_router(customers.router, prefix="/api/v1")
    app.include_router(tasks.router, prefix="/api/v1")
    app.include_router(appointments.router, prefix="/api/v1")
    app.include_router(misc.router, prefix="/api/v1")

    @app.on_event("startup")
    def _startup():
        # Convenience for local/dev; production uses Alembic migrations.
        if settings.app_env != "production":
            init_db()

    return app


app = create_app()