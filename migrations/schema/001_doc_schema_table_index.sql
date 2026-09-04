CREATE EXTENSION IF NOT EXISTS vector;


/*
 * permission level :
 * 
 * 0 -> lowest level
 * 
 * 999 -> admin
 * 
 * 
 * 
 */


-- document schema
CREATE SCHEMA IF NOT EXISTS doc;


CREATE TABLE IF NOT EXISTS doc.documents (
    document_id BIGINT GENERATED ALWAYS AS IDENTITY,
    file_path VARCHAR(512) NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    content TEXT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    permission_level INT NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT pk_documents_document_id 
        PRIMARY KEY (document_id),

    CONSTRAINT uq_documents_content_hash 
        UNIQUE (content_hash),

    CONSTRAINT chk_documents_status 
        CHECK (status IN ('PENDING', 'PROCESSED', 'FAILED'))
);

CREATE INDEX IF NOT EXISTS idx_documents_permission_level
ON doc.documents (permission_level);

CREATE INDEX IF NOT EXISTS idx_documents_created_at
ON doc.documents (created_at);

CREATE INDEX IF NOT EXISTS idx_documents_metadata_gin
ON doc.documents USING GIN (metadata);



CREATE TABLE IF NOT EXISTS doc.chunks (
    chunk_id BIGINT GENERATED ALWAYS AS IDENTITY,
    document_id BIGINT NOT NULL,
    parent_chunk_id BIGINT,
    chunk_index INT NOT NULL,
    chunk_content TEXT NOT NULL,
    chunk_vector VECTOR(768) NOT NULL,
    start_char INT,
    end_char INT,
    permission_level INT NOT NULL DEFAULT 0,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT pk_chunks_chunk_id 
        PRIMARY KEY (chunk_id),

    CONSTRAINT fk_chunks_document_id 
        FOREIGN KEY (document_id) 
        REFERENCES doc.documents(document_id) 
        ON DELETE CASCADE,

    CONSTRAINT fk_chunks_parent_chunk_id 
        FOREIGN KEY (parent_chunk_id) 
        REFERENCES doc.chunks(chunk_id) 
        ON DELETE SET NULL,
        
    CONSTRAINT uq_chunks_doc_id_chunk_index
    	UNIQUE (document_id , chunk_index)
);


CREATE INDEX IF NOT EXISTS idx_chunks_permission_level
ON doc.chunks (permission_level);

CREATE INDEX IF NOT EXISTS idx_chunks_document_id
ON doc.chunks (document_id);

CREATE INDEX IF NOT EXISTS idx_chunks_parent_chunk_id
ON doc.chunks (parent_chunk_id);

CREATE INDEX IF NOT EXISTS idx_chunks_metadata_gin
ON doc.chunks USING GIN (metadata);

CREATE INDEX IF NOT EXISTS idx_chunks_chunk_vector_hnsw 
ON doc.chunks
USING hnsw (chunk_vector vector_cosine_ops);


