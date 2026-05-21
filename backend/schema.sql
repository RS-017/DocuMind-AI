-- ==========================================================================
-- schema.sql - DocuMind AI Database Schema
-- Run this in pgAdmin Query Tool after creating the 'documind_db' database.
-- ==========================================================================

-- Step 1: Create the database (run separately if not already created)
-- CREATE DATABASE documind_db;

-- Step 2: Connect to documind_db, then run everything below.

-- ── Documents Table ──────────────────────────────────────────────────────────
-- Stores metadata about each uploaded PDF file.
CREATE TABLE IF NOT EXISTS documents (
    id              SERIAL PRIMARY KEY,
    filename        VARCHAR(255) NOT NULL,
    filepath        VARCHAR(500) NOT NULL,
    file_size       INTEGER,
    page_count      INTEGER,
    upload_date     TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    is_processed    VARCHAR(20) DEFAULT 'pending'
);

-- Index on upload_date for faster sorting in the document library
CREATE INDEX IF NOT EXISTS idx_documents_upload_date ON documents (upload_date DESC);


-- ── Chats Table ──────────────────────────────────────────────────────────────
-- Stores every Q&A exchange linked to a specific document.
CREATE TABLE IF NOT EXISTS chats (
    id              SERIAL PRIMARY KEY,
    document_id     INTEGER NOT NULL,
    question        TEXT NOT NULL,
    answer          TEXT NOT NULL,
    timestamp       TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),

    -- Foreign key: deleting a document cascades to its chats
    CONSTRAINT fk_chats_document
        FOREIGN KEY (document_id)
        REFERENCES documents (id)
        ON DELETE CASCADE
);

-- Index on document_id for fast history lookups
CREATE INDEX IF NOT EXISTS idx_chats_document_id ON chats (document_id);

-- Index on timestamp for ordering chat history
CREATE INDEX IF NOT EXISTS idx_chats_timestamp ON chats (timestamp DESC);
