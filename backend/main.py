"""
main.py - FastAPI Application Entry Point
Configures the app, CORS, routers, and lifecycle events.
Run with: uvicorn backend.main:app --reload
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.database import engine, Base
from backend.routes.pdf_routes import router as pdf_router
from backend.routes.chat_routes import router as chat_router

# ── Logging Configuration ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


# ── Lifespan (Startup / Shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events.
    - Creates DB tables if they don't exist
    - Ensures upload/vector_store directories exist
    """
    logger.info("🚀 DocuMind AI starting up…")

    # Create all tables defined in models.py
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables ready.")

    # Ensure storage directories exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.VECTOR_STORE_DIR, exist_ok=True)
    logger.info(f"✅ Storage directories ready: {settings.UPLOAD_DIR}")

    yield  # Application runs here

    logger.info("👋 DocuMind AI shutting down.")


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="DocuMind AI",
    description="AI-powered PDF chat application using RAG (Retrieval-Augmented Generation)",
    version="1.0.0",
    docs_url="/api/docs",       # Swagger UI
    redoc_url="/api/redoc",     # ReDoc UI
    lifespan=lifespan
)


# ── CORS Middleware ────────────────────────────────────────────────────────────
# Allow all origins in development; restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ── API Routers ────────────────────────────────────────────────────────────────
app.include_router(pdf_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


# ── Frontend Static Files ──────────────────────────────────────────────────────
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="frontend")

    @app.get("/", include_in_schema=False)
    async def serve_home():
        """Serve the frontend home page."""
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

    @app.get("/chat", include_in_schema=False)
    async def serve_chat():
        """Serve the frontend chat page."""
        return FileResponse(os.path.join(FRONTEND_DIR, "chat.html"))


# ── Health Check ──────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["Health"])
async def health_check():
    """Quick health check endpoint to verify the server is running."""
    return {
        "status": "healthy",
        "service": "DocuMind AI",
        "version": "1.0.0"
    }


# ── Dev Server Entry Point ─────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
