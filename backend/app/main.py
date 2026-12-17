import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.db import close_db, init_db
from app.middleware import ObservabilityMiddleware, render_prometheus_metrics
from app.routers import auth, projects, proposals, reports, tasks, transcripts, users
from app.seed import seed_demo_workspace, seed_first_admin


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    await seed_first_admin()
    await seed_demo_workspace()
    yield
    await close_db()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(ObservabilityMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    app.include_router(users.router, prefix="/api/users", tags=["users"])
    app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
    app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
    app.include_router(transcripts.router, prefix="/api/transcripts", tags=["transcripts"])
    app.include_router(proposals.router, prefix="/api/proposals", tags=["proposals"])
    app.include_router(reports.router, prefix="/api/reports", tags=["reports"])

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/version")
    async def version() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "version": "1.2.0",
            "git_sha": os.getenv("GIT_SHA", "dev"),
        }

    @app.get("/api/metrics")
    async def metrics() -> PlainTextResponse:
        return PlainTextResponse(
            render_prometheus_metrics(),
            media_type="text/plain; version=0.0.4",
        )

    return app


app = create_app()
