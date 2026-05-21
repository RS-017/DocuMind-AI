"""
schemas.py - Pydantic Schemas
Used for request validation and response serialization.
Pydantic ensures type safety at the API boundary.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


# ── Document Schemas ──────────────────────────────────────────────────────────

class DocumentBase(BaseModel):
    """Shared fields between create and response schemas."""
    filename: str
    file_size: Optional[int] = None
    page_count: Optional[int] = None


class DocumentCreate(DocumentBase):
    """Fields required when creating a document record."""
    filepath: str


class DocumentResponse(DocumentBase):
    """Full document record returned by the API."""
    id: int
    filepath: str
    upload_date: datetime
    is_processed: str

    class Config:
        from_attributes = True  # Allows ORM model → Pydantic conversion


class DocumentListResponse(BaseModel):
    """Paginated list of documents."""
    total: int
    documents: List[DocumentResponse]


# ── Chat Schemas ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Request body for asking a question about a document."""
    document_id: int
    question: str


class ChatResponse(BaseModel):
    """Single chat record returned by the API."""
    id: int
    document_id: int
    question: str
    answer: str
    timestamp: datetime

    class Config:
        from_attributes = True


class ChatHistoryResponse(BaseModel):
    """All past chats for a specific document."""
    document_id: int
    total: int
    chats: List[ChatResponse]


# ── Generic Response Schemas ───────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    """Generic success wrapper."""
    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    """Generic error wrapper."""
    success: bool = False
    error: str
    detail: Optional[str] = None
