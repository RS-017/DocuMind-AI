"""
chat_routes.py - Chat & Q&A Routes
Handles question answering against uploaded PDFs and chat history retrieval.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Chat, Document
from backend.schemas import ChatRequest, ChatResponse, ChatHistoryResponse
from backend.services.embedding_service import generate_query_embedding
from backend.services.vector_service import similarity_search, index_exists
from backend.services.ai_service import generate_answer

logger = logging.getLogger(__name__)

# All routes in this file will be prefixed with /chat
router = APIRouter(prefix="/chat", tags=["Chat & Q&A"])


@router.post("/ask", response_model=ChatResponse, status_code=201)
async def ask_question(payload: ChatRequest, db: Session = Depends(get_db)):
    """
    POST /chat/ask
    The core RAG endpoint. Given a document_id and a question:

    1. Validate document exists and is fully processed
    2. Embed the question using Gemini embedding API
    3. Run similarity search on the document's FAISS index
    4. Send retrieved context + question to Gemini for answer generation
    5. Persist the Q&A pair in the database
    6. Return the chat record

    Request Body:
        {
          "document_id": 1,
          "question": "What is the main topic of this document?"
        }
    """
    # ── Step 1: Validate document ──────────────────────────────────────────
    doc = db.query(Document).filter(Document.id == payload.document_id).first()
    if not doc:
        raise HTTPException(
            status_code=404,
            detail=f"Document {payload.document_id} not found."
        )

    if doc.is_processed == "pending" or doc.is_processed == "processing":
        raise HTTPException(
            status_code=202,
            detail="Document is still being processed. Please wait a moment and try again."
        )

    if doc.is_processed == "failed":
        raise HTTPException(
            status_code=422,
            detail="Document processing failed. The PDF may be image-based or unreadable."
        )

    if not index_exists(payload.document_id):
        raise HTTPException(
            status_code=422,
            detail="Vector index not found for this document. Please re-upload the PDF."
        )

    # ── Step 2: Embed the user's question ─────────────────────────────────
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    logger.info(f"Question for doc {payload.document_id}: '{question[:80]}…'")

    try:
        query_embedding = generate_query_embedding(question)
    except Exception as e:
        logger.error(f"Embedding error: {e}")
        raise HTTPException(status_code=502, detail=f"Failed to generate question embedding: {str(e)}")

    # ── Step 3: Retrieve relevant chunks ──────────────────────────────────
    try:
        relevant_chunks = similarity_search(payload.document_id, query_embedding)
    except FileNotFoundError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Vector search error: {e}")
        raise HTTPException(status_code=500, detail=f"Vector search failed: {str(e)}")

    # ── Step 4: Generate AI answer ────────────────────────────────────────
    answer = await generate_answer(question, relevant_chunks)

    # ── Step 5: Persist Q&A to database ──────────────────────────────────
    chat_record = Chat(
        document_id=payload.document_id,
        question=question,
        answer=answer
    )
    db.add(chat_record)
    db.commit()
    db.refresh(chat_record)

    logger.info(f"Saved chat record id={chat_record.id}")
    return chat_record


@router.get("/history/{doc_id}", response_model=ChatHistoryResponse)
async def get_chat_history(
    doc_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    GET /chat/history/{doc_id}
    Returns the full Q&A history for a given document, ordered newest first.

    Query Params:
        skip  - Offset for pagination (default: 0)
        limit - Max records to return (default: 50)
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")

    total = db.query(Chat).filter(Chat.document_id == doc_id).count()
    chats = (
        db.query(Chat)
        .filter(Chat.document_id == doc_id)
        .order_by(Chat.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "document_id": doc_id,
        "total": total,
        "chats": chats
    }


@router.delete("/history/{doc_id}")
async def clear_chat_history(doc_id: int, db: Session = Depends(get_db)):
    """
    DELETE /chat/history/{doc_id}
    Clears all chat history for a given document.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")

    deleted = db.query(Chat).filter(Chat.document_id == doc_id).delete()
    db.commit()

    return {"message": f"Cleared {deleted} chat record(s) for document {doc_id}."}
