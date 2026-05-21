"""
vector_service.py - FAISS Vector Store Management
Handles creating, saving, loading, and querying FAISS indexes.
Each document gets its own isolated FAISS index stored on disk.
"""

import os
import json
import logging
import numpy as np
from typing import List, Tuple

import faiss

from backend.config import settings

logger = logging.getLogger(__name__)


def _index_path(doc_id: int) -> str:
    """Returns the file path for a document's FAISS index binary."""
    return os.path.join(settings.VECTOR_STORE_DIR, f"doc_{doc_id}.faiss")


def _meta_path(doc_id: int) -> str:
    """Returns the file path for a document's chunk metadata JSON."""
    return os.path.join(settings.VECTOR_STORE_DIR, f"doc_{doc_id}_chunks.json")


def build_and_save_index(doc_id: int, chunks: List[str], embeddings: List[List[float]]) -> None:
    """
    Builds a FAISS IndexFlatIP (inner-product) index from the given embeddings,
    then saves both the index and the original chunk texts to disk.

    Inner-product is equivalent to cosine similarity when vectors are L2-normalised.

    Args:
        doc_id:     Database ID of the document.
        chunks:     List of text chunks (used to map back from index results).
        embeddings: Corresponding embedding vectors.
    """
    vectors = np.array(embeddings, dtype=np.float32)

    # L2-normalise so that inner-product == cosine similarity
    faiss.normalize_L2(vectors)

    dimension = vectors.shape[1]
    index = faiss.IndexFlatIP(dimension)  # Exact cosine similarity search
    index.add(vectors)

    # Persist the FAISS index
    faiss.write_index(index, _index_path(doc_id))

    # Persist the raw chunk texts so we can return them during search
    with open(_meta_path(doc_id), "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False)

    logger.info(f"Saved FAISS index for doc {doc_id}: {index.ntotal} vectors, dim={dimension}")


def load_index(doc_id: int) -> Tuple[faiss.Index, List[str]]:
    """
    Loads the FAISS index and chunk texts for a given document from disk.

    Returns:
        (faiss_index, chunks_list)

    Raises:
        FileNotFoundError: If the index has not been built yet.
    """
    idx_path = _index_path(doc_id)
    meta_path = _meta_path(doc_id)

    if not os.path.exists(idx_path):
        raise FileNotFoundError(
            f"No vector index found for document {doc_id}. "
            "Please ensure the document was processed successfully."
        )

    index = faiss.read_index(idx_path)

    with open(meta_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    logger.info(f"Loaded FAISS index for doc {doc_id}: {index.ntotal} vectors")
    return index, chunks


def similarity_search(
    doc_id: int,
    query_embedding: List[float],
    top_k: int = None
) -> List[str]:
    """
    Performs a cosine similarity search against a document's FAISS index.

    Args:
        doc_id:          Document to search against.
        query_embedding: Embedding vector for the user's question.
        top_k:           Number of top results to return (defaults to settings.TOP_K_RESULTS).

    Returns:
        List of the most relevant text chunks, ordered by similarity.
    """
    if top_k is None:
        top_k = settings.TOP_K_RESULTS

    index, chunks = load_index(doc_id)

    query_vector = np.array([query_embedding], dtype=np.float32)
    faiss.normalize_L2(query_vector)

    # Search returns distances and indices arrays
    distances, indices = index.search(query_vector, min(top_k, index.ntotal))

    relevant_chunks = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx >= 0:  # FAISS returns -1 for empty slots
            relevant_chunks.append(chunks[idx])
            logger.debug(f"  Chunk {idx} — similarity: {dist:.4f}")

    logger.info(f"Retrieved {len(relevant_chunks)} chunks for doc {doc_id}")
    return relevant_chunks


def index_exists(doc_id: int) -> bool:
    """Checks whether a FAISS index already exists for the given document."""
    return os.path.exists(_index_path(doc_id))


def delete_index(doc_id: int) -> None:
    """Removes the FAISS index and metadata files for a document (cleanup)."""
    for path in [_index_path(doc_id), _meta_path(doc_id)]:
        if os.path.exists(path):
            os.remove(path)
            logger.info(f"Deleted vector store file: {path}")
