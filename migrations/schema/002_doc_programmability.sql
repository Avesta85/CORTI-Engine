
-- doc views

CREATE OR REPLACE VIEW doc.v_chunks_searchable AS
SELECT 
  c.chunk_id,
  c.document_id,
  c.parent_chunk_id,
  c.chunk_index,
  c.chunk_content,
  c.chunk_vector,
  c.start_char,
  c.end_char,
  c.permission_level AS chunk_permission_level,
  c.metadata AS chunk_metadata,
  d.permission_level AS document_permission_level,
  d.metadata AS doc_metadata
FROM doc.chunks AS c
JOIN doc.documents AS d
	ON d.document_id = c.document_id
WHERE d.status = 'PROCESSED';


-- doc functions

CREATE OR REPLACE FUNCTION doc.fn_get_document_by_hash(
	p_content_hash VARCHAR(64)
)
RETURNS TABLE (
	document_id BIGINT,
	file_path VARCHAR(512),
	status VARCHAR(32),
	permission_level INT,
	metadata JSONB
)
LANGUAGE SQL
STABLE
AS $$
	SELECT 
        document_id, 
        file_path, 
        status, 
        permission_level, 
        metadata
    FROM doc.documents
    WHERE content_hash = p_content_hash;	
$$;

CREATE OR REPLACE FUNCTION doc.fn_upsert_document(
	p_file_path VARCHAR(512),
	p_content_hash VARCHAR(64),
	p_content TEXT,
	p_mime_type VARCHAR(100),
	p_permission_level INT ,
	p_metadata JSONB DEFAULT '{}'::jsonb
)
RETURNS BIGINT
LANGUAGE plpgsql
AS $$
DECLARE 
	v_document_id BIGINT;
	v_old_permission_level INT;
BEGIN
	SELECT d.permission_level
	INTO v_old_permission_level
	FROM doc.documents AS d
	WHERE d.content_hash = p_content_hash;

	
	INSERT INTO doc.documents(
		file_path, content_hash, content, mime_type, permission_level, metadata, status
	) VALUES (
        p_file_path, p_content_hash, p_content, p_mime_type, p_permission_level, p_metadata, 'PENDING'
    )
	ON CONFLICT (content_hash) DO UPDATE
    SET file_path = EXCLUDED.file_path,
        content = EXCLUDED.content,
        mime_type = EXCLUDED.mime_type,
        permission_level = EXCLUDED.permission_level,
        metadata = EXCLUDED.metadata,
        updated_at = NOW()
    RETURNING document_id INTO v_document_id;
	
	IF COALESCE(v_old_permission_level , 0) < p_permission_level THEN
		UPDATE doc.chunks
		SET permission_level = p_permission_level
		WHERE document_id = v_document_id AND permission_level < p_permission_level;
	END IF;

	
    RETURN v_document_id;
END;
$$;


CREATE OR REPLACE FUNCTION doc.fn_update_document_status(
    p_document_id BIGINT,
    p_status VARCHAR(32),
    p_total_chunked_number INT DEFAULT 0
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE doc.documents
    SET status = p_status,
        updated_at = NOW()
    WHERE document_id = p_document_id;
END;
$$;


CREATE OR REPLACE FUNCTION doc.fn_bulk_create_chunks(
    p_chunks JSONB
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
  IF p_chunks IS NULL OR jsonb_typeof(p_chunks) <> 'array' THEN
    RAISE EXCEPTION 'p_chunks must be a JSON array';
  END IF;

    INSERT INTO doc.chunks (
        document_id,
        parent_chunk_id,
        chunk_index,
        chunk_content,
        chunk_vector,
        start_char,
        end_char,
        permission_level,
        metadata
    )
    SELECT 
        (elem->>'document_id')::BIGINT,
        (elem->>'parent_chunk_id')::BIGINT,
        (elem->>'chunk_index')::INT,
        elem->>'chunk_content',
        (elem->>'chunk_vector')::vector(768),
        (elem->>'start_char')::INT,
        (elem->>'end_char')::INT,
        COALESCE((elem->>'permission_level')::INT, 0),
        COALESCE(elem->'metadata', '{}'::jsonb)
    FROM jsonb_array_elements(p_chunks) AS elem;
END;
$$;


-- next -> (current index , min(max_index , current index + number)]

CREATE OR REPLACE FUNCTION doc.fn_get_next_chunks(
    p_document_id BIGINT,
    p_chunk_index INT,
    p_number INT DEFAULT 1,
    p_permission_level INT DEFAULT 0
)
RETURNS TABLE (
    chunk_id BIGINT,
    chunk_index INT,
    chunk_content TEXT,
    start_char INT,
    end_char INT
)
LANGUAGE SQL
STABLE
AS $$

WITH temp_chunks AS (
	SELECT 
        chunk_id,
        document_id,
        chunk_index,
        chunk_content,
        start_char,
        end_char
    FROM doc.chunks
    WHERE document_id = p_document_id
      AND (permission_level <= p_permission_level)
      AND chunk_index BETWEEN (p_chunk_index + 1) AND (p_chunk_index + p_number)
    ORDER BY chunk_index ASC
)

SELECT
    chunk_id,
    chunk_index,
    chunk_content,
    start_char,
    end_char
FROM temp_chunks AS tc
JOIN doc.documents AS d ON tc.document_id = d.document_id
WHERE d.permission_level <= p_permission_level AND d.status = 'PROCESSED'
ORDER BY chunk_index ASC;

$$;

-- prev -> [max(0, current index - number), current index)

CREATE OR REPLACE FUNCTION doc.fn_get_prev_chunks(
    p_document_id BIGINT,
    p_chunk_index INT,
    p_number INT DEFAULT 1,
    p_permission_level INT DEFAULT 0
)
RETURNS TABLE (
    chunk_id BIGINT,
    chunk_index INT,
    chunk_content TEXT,
    start_char INT,
    end_char INT
)
LANGUAGE SQL
STABLE
AS $$

WITH temp_chunks AS (
	SELECT 
        chunk_id,
        document_id,
        chunk_index,
        chunk_content,
        start_char,
        end_char
    FROM doc.chunks
    WHERE document_id = p_document_id
      AND (permission_level <= p_permission_level)
      AND chunk_index BETWEEN (p_chunk_index - p_number) AND (p_chunk_index -1)
    ORDER BY chunk_index ASC
)

SELECT
    chunk_id,
    chunk_index,
    chunk_content,
    start_char,
    end_char
FROM temp_chunks AS tc
JOIN doc.documents AS d ON tc.document_id = d.document_id
WHERE d.permission_level <= p_permission_level AND d.status = 'PROCESSED'
ORDER BY chunk_index ASC;


$$;

CREATE OR REPLACE FUNCTION doc.fn_delete_document(
	p_document_id BIGINT
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
	DELETE FROM doc.documents WHERE document_id = p_document_id;
END;
$$;
	
-- search functions



CREATE OR REPLACE FUNCTION doc.fn_search_similar_chunks(
	p_query_vector VECTOR(768),
	p_user_permission_level INT,
	p_limit INT DEFAULT 5,
	p_similarity_threshold FLOAT DEFAULT 0.7
)
RETURNS TABLE (
	chunk_id BIGINT,
  	document_id BIGINT,
  	parent_chunk_id BIGINT,
  	chunk_index INT,
  	similarity FLOAT,
  	content TEXT,
  	start_char INT,
  	end_char INT,
  	chunk_metadata JSONB,
  	doc_metadata JSONB
)
LANGUAGE SQL
STABLE
SET hnsw.ef_search = 128
AS $$
WITH candidates AS (
  SELECT
    c.chunk_id,
    c.document_id,
    c.parent_chunk_id,
    c.chunk_index,
    c.chunk_content,
    c.start_char,
    c.end_char,
    c.chunk_metadata,
    c.doc_metadata,
  	c.chunk_vector <=> p_query_vector AS distance
  FROM doc.v_chunks_searchable AS c
  WHERE	GREATEST(c.document_permission_level, c.chunk_permission_level) <= p_user_permission_level
  ORDER BY c.chunk_vector <=> p_query_vector
  LIMIT GREATEST(COALESCE(p_limit, 5), 1)::BIGINT * 3
)

SELECT
  candidates.chunk_id,
  candidates.document_id,
  candidates.parent_chunk_id,
  candidates.chunk_index,
  (1 - candidates.distance)::FLOAT AS similarity,
  candidates.chunk_content AS content,
  candidates.start_char,
  candidates.end_char,
  candidates.chunk_metadata,
  candidates.doc_metadata
FROM candidates
WHERE (1 - candidates.distance) >= COALESCE(p_similarity_threshold, 0.0)
ORDER BY candidates.distance
LIMIT GREATEST(COALESCE(p_limit, 5), 1)::BIGINT;

$$;








