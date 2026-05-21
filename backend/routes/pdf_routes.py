"""
pdf_routes.py - PDF Upload & Document Management Routes
Handles file upload, background processing, and document listing.
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, BackgroundTasks
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Document
from backend.schemas import DocumentResponse, DocumentListResponse, SuccessResponse
from backend.services.pdf_service import validate_pdf, save_upload, extract_text_from_pdf
from backend.services.embedding_service import split_text_into_chunks, generate_embeddings_for_chunks
from backend.services.vector_service import build_and_save_index, index_exists

logger = logging.getLogger(__name__)

# All routes in this file will be prefixed with /pdf
router = APIRouter(prefix="/pdf", tags=["PDF Management"])


# ── Background Processing Task ────────────────────────────────────────────────

def process_pdf_background(doc_id: int, file_path: str, db_url: str) -> None:
    """
    Runs in a background thread after the upload endpoint returns.
    1. Extracts text from PDF
    2. Splits into chunks
    3. Generates embeddings
    4. Saves FAISS vector index

    Uses a fresh DB session since this runs outside the request context.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.models import Document as DocModel

    engine = create_engine(db_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        doc = db.query(DocModel).filter(DocModel.id == doc_id).first()
        if not doc:
            return

        # Mark as processing
        doc.is_processed = "processing"
        db.commit()

        logger.info(f"[BG] Processing doc {doc_id}: {file_path}")

        # Step 1: Extract text
        full_text, page_count = extract_text_from_pdf(file_path)
        doc.page_count = page_count

        # Step 2: Split into chunks
        chunks = split_text_into_chunks(full_text)

        # Step 3: Generate embeddings
        embeddings = generate_embeddings_for_chunks(chunks)

        # Step 4: Build & save FAISS index
        build_and_save_index(doc_id, chunks, embeddings)

        doc.is_processed = "done"
        db.commit()
        logger.info(f"[BG] Doc {doc_id} processed successfully.")

    except Exception as e:
        logger.error(f"[BG] Processing failed for doc {doc_id}: {e}")
        try:
            doc = db.query(DocModel).filter(DocModel.id == doc_id).first()
            if doc:
                doc.is_processed = "failed"
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    POST /pdf/upload
    Accepts a PDF file, saves it, creates a DB record, and schedules
    background processing (text extraction → embeddings → FAISS index).

    Returns the created document record immediately (status: 'pending').
    """
    # 1. Validate file type
    validate_pdf(file)

    # 2. Create a preliminary DB record to get the auto-generated ID
    doc = Document(
        filename=file.filename,
        filepath="",          # Will be updated after saving
        is_processed="pending"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 3. Save the file using the new doc ID
    file_path, file_size = save_upload(file, doc.id)

    # 4. Update DB record with actual path and size
    doc.filepath = file_path
    doc.file_size = file_size
    db.commit()
    db.refresh(doc)

    # 5. Schedule background processing (non-blocking)
    from backend.config import settings
    background_tasks.add_task(
        process_pdf_background,
        doc.id,
        file_path,
        settings.DATABASE_URL
    )

    logger.info(f"Uploaded PDF: {file.filename} → doc_id={doc.id}")
    return doc


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    GET /pdf/documents
    Returns a paginated list of all uploaded documents.
    """
    total = db.query(Document).count()
    documents = (
        db.query(Document)
        .order_by(Document.upload_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {"total": total, "documents": documents}


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
async def get_document(doc_id: int, db: Session = Depends(get_db)):
    """
    GET /pdf/documents/{doc_id}
    Returns a single document record by ID.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
    return doc


@router.delete("/documents/{doc_id}", response_model=SuccessResponse)
async def delete_document(doc_id: int, db: Session = Depends(get_db)):
    """
    DELETE /pdf/documents/{doc_id}
    Deletes a document record, its uploaded file, and its FAISS index.
    """
    import os
    from backend.services.vector_service import delete_index

    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")

    # Remove the uploaded file
    if os.path.exists(doc.filepath):
        os.remove(doc.filepath)

    # Remove the FAISS index files
    delete_index(doc_id)

    # Remove DB record (cascades to chats)
    db.delete(doc)
    db.commit()

    return {"message": f"Document {doc_id} deleted successfully."}
