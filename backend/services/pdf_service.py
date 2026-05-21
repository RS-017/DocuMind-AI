"""
pdf_service.py - PDF Processing Service
Handles file validation, saving, and text extraction from PDF files.
"""

import os
import shutil
import logging
from pathlib import Path
from typing import Tuple

from fastapi import UploadFile, HTTPException
from pypdf import PdfReader

from backend.config import settings

logger = logging.getLogger(__name__)


def validate_pdf(file: UploadFile) -> None:
    """
    Validates that the uploaded file is a PDF by checking:
    1. File extension
    2. MIME content type
    Raises HTTPException if validation fails.
    """
    # Check file extension
    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{ext}'. Only PDF files are accepted."
        )

    # Check MIME type (browsers send this as content_type)
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(
            status_code=400,
            detail="File content type must be application/pdf."
        )


def save_upload(file: UploadFile, doc_id: int) -> Tuple[str, int]:
    """
    Saves an uploaded file to the uploads/ directory.
    Returns (file_path, file_size_bytes).
    """
    # Build a unique filename using the document ID to avoid collisions
    safe_name = f"doc_{doc_id}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_name)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(file_path)

        # Guard against files that are too large
        if file_size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
            os.remove(file_path)
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB."
            )

        logger.info(f"Saved PDF → {file_path} ({file_size} bytes)")
        return file_path, file_size

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise HTTPException(status_code=500, detail="Could not save the uploaded file.")


def extract_text_from_pdf(file_path: str) -> Tuple[str, int]:
    """
    Extracts all text from a PDF using pypdf.
    Returns (full_text, page_count).

    - Iterates over every page
    - Strips whitespace and joins pages with double newlines
    """
    try:
        reader = PdfReader(file_path)
        page_count = len(reader.pages)
        pages_text = []

        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                # Clean whitespace and normalise line endings
                cleaned = " ".join(text.split())
                pages_text.append(cleaned)
            else:
                logger.warning(f"Page {i + 1} yielded no text (may be image-based).")

        full_text = "\n\n".join(pages_text)

        if not full_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted. The PDF may be image-based or password-protected."
            )

        logger.info(f"Extracted {len(full_text)} characters from {page_count} pages.")
        return full_text, page_count

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting text: {e}")
        raise HTTPException(status_code=500, detail=f"PDF text extraction failed: {str(e)}")
