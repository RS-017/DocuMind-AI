"""
ai_service.py - Gemini AI Answer Generation
Builds the RAG prompt from retrieved context and user question,
then sends it to the Gemini generative model to produce an answer.
"""

import logging
from typing import List

import google.generativeai as genai
from fastapi import HTTPException

from backend.config import settings

logger = logging.getLogger(__name__)

# Configure Gemini once at module load time
genai.configure(api_key=settings.GEMINI_API_KEY)

# Use Gemini 1.5 Flash for fast, cost-effective responses
GENERATIVE_MODEL = "gemini-1.5-flash"


def build_rag_prompt(question: str, context_chunks: List[str]) -> str:
    """
    Constructs a Retrieval-Augmented Generation (RAG) prompt.

    The prompt instructs Gemini to:
    - Only use the provided context to answer
    - Be concise and accurate
    - Admit when it doesn't know the answer

    Args:
        question:       The user's natural language question.
        context_chunks: Relevant text chunks retrieved from the vector store.

    Returns:
        A formatted prompt string ready to send to Gemini.
    """
    context = "\n\n---\n\n".join(context_chunks)

    prompt = f"""You are DocuMind, an intelligent AI assistant that answers questions based strictly on provided document content.

## Instructions:
- Answer ONLY using the information found in the context below.
- If the answer is not present in the context, clearly state: "I couldn't find that information in the provided document."
- Be concise, accurate, and professional.
- Use bullet points or numbered lists when listing multiple items.
- Do NOT make up facts or reference external knowledge.

## Context from Document:
{context}

## User Question:
{question}

## Answer:"""

    return prompt


async def generate_answer(question: str, context_chunks: List[str]) -> str:
    """
    Sends the RAG prompt to Gemini and returns the generated answer.

    Args:
        question:       The user's question.
        context_chunks: Retrieved context chunks for this question.

    Returns:
        AI-generated answer string.

    Raises:
        HTTPException: If Gemini API call fails.
    """
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured. Please add it to your .env file."
        )

    if not context_chunks:
        return (
            "I couldn't find relevant information in the document to answer your question. "
            "Please try rephrasing your question or upload a more relevant document."
        )

    try:
        prompt = build_rag_prompt(question, context_chunks)

        model = genai.GenerativeModel(GENERATIVE_MODEL)

        # generation_config controls output style
        generation_config = genai.types.GenerationConfig(
            temperature=0.2,        # Low temp → more factual, less creative
            max_output_tokens=1024, # Limit response length
            top_p=0.8,
            top_k=40
        )

        response = model.generate_content(
            prompt,
            generation_config=generation_config
        )

        # Extract text from the response
        if response.candidates and response.candidates[0].content.parts:
            answer = response.candidates[0].content.parts[0].text.strip()
        else:
            answer = "I was unable to generate a response. Please try again."

        logger.info(f"Generated answer ({len(answer)} chars) for: '{question[:60]}…'")
        return answer

    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"AI service error: {str(e)}"
        )
