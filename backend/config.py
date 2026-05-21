"""
config.py - Application Configuration
Loads all environment variables and provides them as typed settings.
"""

import os
from dotenv import load_dotenv

# Load .env file from the project root (one level up from backend/)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))


class Settings:
    """Central configuration class for the entire application."""

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:password@localhost:5432/documind_db"
    )

    # ── Gemini AI ─────────────────────────────────────────────────────────────
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # ── File Upload ───────────────────────────────────────────────────────────
    UPLOAD_DIR: str = os.path.join(os.path.dirname(__file__), "uploads")
    VECTOR_STORE_DIR: str = os.path.join(os.path.dirname(__file__), "vector_store")
    MAX_FILE_SIZE_MB: int = 50  # Maximum allowed upload size in MB
    ALLOWED_EXTENSIONS: set = {"pdf"}

    # ── Text Splitting ────────────────────────────────────────────────────────
    CHUNK_SIZE: int = 1000        # Characters per chunk
    CHUNK_OVERLAP: int = 200      # Overlap between consecutive chunks

    # ── Vector Search ─────────────────────────────────────────────────────────
    TOP_K_RESULTS: int = 5        # Number of similar chunks to retrieve

    # ── CORS ──────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: list = ["*"]  # Adjust for production


# Singleton instance used throughout the app
settings = Settings()

# Ensure required directories exist on startup
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.VECTOR_STORE_DIR, exist_ok=True)
