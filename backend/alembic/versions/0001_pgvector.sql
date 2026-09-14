-- Run before bootstrapping a new PostgreSQL/Supabase schema.
CREATE EXTENSION IF NOT EXISTS vector;
-- Existing installations created with the old JSON fallback can migrate explicitly:
-- ALTER TABLE document_chunks ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector;
-- CREATE INDEX IF NOT EXISTS document_chunks_embedding_idx
--   ON document_chunks USING hnsw (embedding vector_cosine_ops);
