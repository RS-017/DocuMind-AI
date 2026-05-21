"""
embedding_service.py - Text Chunking & Embedding Generation
Uses LangChain's text splitter to chunk PDF text,
then generates vector embeddings via the Gemini Embedding API.
"""

import logging
from typing import List

import google.generativeai as genai
from langchain.text_splitter import RecursiveCharacterTextSplitter

from backend.config import settings

logger = logging.getLogger(__name__)

# Configure the Gemini client once at module load
genai.configure(api_key=settings.GEMINI_API_KEY)

# Gemini embedding model name
EMBEDDING_MODEL = "models/embedding-001"


def split_text_into_chunks(text: str) -> List[str]:
    """
    Splits a large text into smaller, overlapping chunks suitable for embedding.

    Uses RecursiveCharacterTextSplitter which tries to split at:
    1. Paragraph boundaries  (\n\n)
    2. Sentence boundaries   (\n)
    3. Word boundaries       (space)
    4. Character level       (fallback)

    Args:
        text: Full extracted text from a PDF.

    Returns:
        List of text chunks.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = splitter.split_text(text)
    logger.info(f"Split text into {len(chunks)} chunks "
                f"(size={settings.CHUNK_SIZE}, overlap={settings.CHUNK_OVERLAP})")
    return chunks


def generate_embedding(text: str) -> List[float]:
    """
    Generates a single embedding vector for the given text using Gemini.

    Args:
        text: A single text chunk or query string.

    Returns:
        List of floats representing the embedding vector.
    """
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=text,
        task_type="retrieval_document"
    )
    return result["embedding"]


def generate_query_embedding(query: str) -> List[float]:
    """
    Generates an embedding optimised for querying (semantic search).
    Uses task_type="retrieval_query" for best similarity search results.

    Args:
        query: The user's natural language question.

    Returns:
        Embedding vector as a list of floats.
    """
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=query,
        task_type="retrieval_query"
    )
    return result["embedding"]


def generate_embeddings_for_chunks(chunks: List[str]) -> List[List[float]]:
    """
    Generates embeddings for a list of text chunks.
    Processes chunks one-by-one to handle rate limits gracefully.

    Args:
        chunks: List of text chunks from a PDF.

    Returns:
        List of embedding vectors (parallel to the chunks list).
    """
    embeddings = []
    for i, chunk in enumerate(chunks):
        try:
            embedding = generate_embedding(chunk)
            embeddings.append(embedding)
            if (i + 1) % 10 == 0:
                logger.info(f"  Generated {i + 1}/{len(chunks)} embeddings…")
        except Exception as e:
            logger.error(f"Failed to embed chunk {i}: {e}")
            raise RuntimeError(f"Embedding generation failed at chunk {i}: {str(e)}")

    logger.info(f"Generated {len(embeddings)} embeddings successfully.")
    return embeddings
