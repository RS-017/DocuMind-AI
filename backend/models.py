"""
models.py - SQLAlchemy ORM Models
Defines the database schema as Python classes.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class Document(Base):
    """
    Represents an uploaded PDF document.
    Stores file metadata and links to associated chat records.
    """
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)          # Original file name
    filepath = Column(String(500), nullable=False)          # Local storage path
    file_size = Column(Integer, nullable=True)              # Size in bytes
    page_count = Column(Integer, nullable=True)             # Number of PDF pages
    upload_date = Column(DateTime, default=datetime.utcnow) # Upload timestamp
    is_processed = Column(String(20), default="pending")    # pending | processing | done | failed

    # One-to-many: one document → many chats
    chats = relationship("Chat", back_populates="document", cascade="all, delete-orphan")


class Chat(Base):
    """
    Represents a single Q&A exchange linked to a document.
    Stores the question, AI answer, and timestamp.
    """
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    question = Column(Text, nullable=False)                 # User's question
    answer = Column(Text, nullable=False)                   # AI-generated answer
    timestamp = Column(DateTime, default=datetime.utcnow)   # When the exchange happened

    # Many-to-one: many chats → one document
    document = relationship("Document", back_populates="chats")
