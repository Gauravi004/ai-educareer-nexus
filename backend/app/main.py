"""
AI EduCareer Nexus — FastAPI Application Entry Point
Initializes the app, registers routers, middleware, and startup/shutdown hooks.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    attendance,
    auth,
    engagement,
    jobs,
    skills,
    students,
    teachers,
    admin,
    websocket,
)
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.session import init_db
from app.services.ai.model_loader import ModelLoader

logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # ── Startup ────────────────────────────────────────────────────
    logger.info("🚀 Starting AI EduCareer Nexus...")
    await init_db()
    await ModelLoader.initialize()  # Pre-load AI models into memory
    logger.info("✅ All services ready.")
    yield
    # ── Shutdown ───────────────────────────────────────────────────
    logger.info("🛑 Shutting down gracefully...")
    await ModelLoader.cleanup()


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI EduCareer Nexus",
        description="End-to-end AI platform from classroom tracking to career placement",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Middleware
    app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Static files
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

    # Routers
    api_prefix = "/api/v1"

    app.include_router(auth.router,       prefix=f"{api_prefix}/auth",       tags=["Authentication"])
    app.include_router(students.router,   prefix=f"{api_prefix}/students",   tags=["Students"])
    app.include_router(teachers.router,   prefix=f"{api_prefix}/teachers",   tags=["Teachers"])
    app.include_router(attendance.router, prefix=f"{api_prefix}/attendance", tags=["Attendance"])
    app.include_router(engagement.router, prefix=f"{api_prefix}/engagement", tags=["Engagement"])
    app.include_router(skills.router,     prefix=f"{api_prefix}/skills",     tags=["Skills"])
    app.include_router(jobs.router,       prefix=f"{api_prefix}/jobs",       tags=["Jobs"])
    app.include_router(admin.router,      prefix=f"{api_prefix}/admin",      tags=["Admin"])
    app.include_router(websocket.router,  prefix="/ws",                      tags=["WebSocket"])

    # ✅ ROOT ROUTE YAHA ADD KAR
    @app.get("/")
    def root():
        return {"message": "🚀 AI EduCareer Nexus API is running!"}

    # Health check
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "healthy", "version": "1.0.0"}

    return app


app = create_app()