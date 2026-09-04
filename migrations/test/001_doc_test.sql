-- ============================================================
-- 001_doc_tests.sql
-- Test file for doc schema and programmability
-- Run with:
-- psql -d your_database -v ON_ERROR_STOP=1 -f 003_doc_tests.sql
-- ============================================================

\set ON_ERROR_STOP on

BEGIN;

-- ============================================================
-- 0. Cleanup previous test data, if any
-- ============================================================

DELETE FROM doc.documents
WHERE content_hash LIKE 'doc_test:%';

-- ============================================================
-- 1. Test helper tables/functions
-- ============================================================

CREATE TEMP TABLE test_results (
    id          SERIAL PRIMARY KEY,
    test_name   TEXT NOT NULL,
    passed      BOOLEAN NOT NULL DEFAULT FALSE,
    detail      TEXT
);

CREATE TEMP TABLE test_search_chunks (
    label       TEXT PRIMARY KEY,
    chunk_id    BIGINT NOT NULL
);

CREATE OR REPLACE FUNCTION pg_temp.test_assert(
    p_name TEXT,
    p_passed BOOLEAN,
    p_detail TEXT DEFAULT NULL
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO test_results(test_name, passed, detail)
    VALUES (p_name, COALESCE(p_passed, FALSE), p_detail);
END;
$$;

-- ============================================================
-- 2. Seed base documents
-- ============================================================

INSERT INTO doc.documents (
    file_path,
    content_hash,
    content,
    mime_type,
    permission_level,
    status,
    metadata
) VALUES
(
    '/test/search_public',
    'doc_test:search_public',
    'public document',
    'text/plain',
    0,
    'PROCESSED',
    '{"scope": "doc_test", "case": "search"}'::jsonb
),
(
    '/test/search_internal',
    'doc_test:search_internal',
    'internal document',
    'text/plain',
    10,
    'PROCESSED',
    '{"scope": "doc_test", "case": "search"}'::jsonb
),
(
    '/test/search_confidential',
    'doc_test:search_confidential',
    'confidential document',
    'text/plain',
    20,
    'PROCESSED',
    '{"scope": "doc_test", "case": "search"}'::jsonb
),
(
    '/test/search_pending',
    'doc_test:search_pending',
    'pending document',
    'text/plain',
    0,
    'PENDING',
    '{"scope": "doc_test", "case": "search"}'::jsonb
),
(
    '/test/seq_doc',
    'doc_test:seq_doc',
    'sequential chunks document',
    'text/plain',
    30,
    'PROCESSED',
    '{"scope": "doc_test", "case": "next_prev"}'::jsonb
),
(
    '/test/bulk_doc',
    'doc_test:bulk_doc',
    'bulk chunks document',
    'text/plain',
    30,
    'PROCESSED',
    '{"scope": "doc_test", "case": "bulk"}'::jsonb
),
(
    '/test/delete_doc',
    'doc_test:delete_doc',
    'delete cascade document',
    'text/plain',
    0,
    'PROCESSED',
    '{"scope": "doc_test", "case": "delete"}'::jsonb
);

-- ============================================================
-- 3. Seed sequential chunks for next/prev tests
-- ============================================================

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
    d.document_id,
    NULL,
    g.i,
    'seq chunk ' || g.i,
    (ARRAY[1.0::float8] || array_fill(0.0::float8, ARRAY[767]))::vector,
    g.i * 10,
    g.i * 10 + 5,
    0,
    '{"scope": "doc_test", "case": "next_prev"}'::jsonb
FROM doc.documents AS d
CROSS JOIN generate_series(0, 4) AS g(i)
WHERE d.content_hash = 'doc_test:seq_doc';

-- ============================================================
-- 4. Seed search chunks
-- ============================================================

DO $$
DECLARE
    v_close_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
    v_far_vector vector := (ARRAY[1.0::float8] || array_fill(0.0::float8, ARRAY[767]))::vector;
    r RECORD;
    v_document_id BIGINT;
    v_chunk_id BIGINT;
BEGIN
    FOR r IN
        SELECT *
        FROM (
            VALUES
                ('doc_test:search_public', 'public_close', 0, 0, 0, 'close'),
                ('doc_test:search_public', 'public_internal', 1, 10, 10, 'close'),
                ('doc_test:search_public', 'public_far', 2, 20, 0, 'far'),
                ('doc_test:search_internal', 'internal_close', 0, 0, 10, 'close'),
                ('doc_test:search_confidential', 'confidential_close', 0, 0, 20, 'close'),
                ('doc_test:search_pending', 'pending_close', 0, 0, 0, 'close')
        ) AS t(
            doc_hash,
            label,
            chunk_index,
            start_char,
            chunk_permission,
            vector_kind
        )
    LOOP
        SELECT document_id
        INTO v_document_id
        FROM doc.documents
        WHERE content_hash = r.doc_hash;

        IF v_document_id IS NULL THEN
            RAISE EXCEPTION 'Setup document not found: %', r.doc_hash;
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
        ) VALUES (
            v_document_id,
            NULL,
            r.chunk_index,
            'test chunk ' || r.label,
            CASE
                WHEN r.vector_kind = 'close' THEN v_close_vector
                ELSE v_far_vector
            END,
            r.start_char,
            r.start_char + 9,
            r.chunk_permission,
            jsonb_build_object(
                'scope', 'doc_test',
                'label', r.label
            )
        )
        RETURNING chunk_id INTO v_chunk_id;

        INSERT INTO test_search_chunks(label, chunk_id)
        VALUES (r.label, v_chunk_id)
        ON CONFLICT (label)
        DO UPDATE SET chunk_id = EXCLUDED.chunk_id;
    END LOOP;

    PERFORM pg_temp.test_assert(
        'setup: search chunks inserted',
        TRUE,
        NULL
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'setup: search chunks inserted',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 5. Test fn_get_document_by_hash
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.fn_get_document_by_hash('doc_test:search_public');

    PERFORM pg_temp.test_assert(
        'fn_get_document_by_hash finds document',
        v_document_id IS NOT NULL,
        'document_id=' || COALESCE(v_document_id::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_get_document_by_hash finds document',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 6. Test fn_upsert_document: insert new document
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_status TEXT;
    v_permission_level INT;
BEGIN
    SELECT doc.fn_upsert_document(
        '/test/upsert_1',
        'doc_test:upsert_1',
        'upsert content v1',
        'text/plain',
        0,
        '{"v": 1}'::jsonb
    )
    INTO v_document_id;

    PERFORM pg_temp.test_assert(
        'fn_upsert_document insert returns document_id',
        v_document_id IS NOT NULL,
        NULL
    );

    SELECT
        status,
        permission_level
    INTO v_status, v_permission_level
    FROM doc.documents
    WHERE document_id = v_document_id;

    PERFORM pg_temp.test_assert(
        'fn_upsert_document insert creates PENDING document with permission 0',
        v_status = 'PENDING' AND v_permission_level = 0,
        'status=' || COALESCE(v_status, 'null') || ', permission=' || COALESCE(v_permission_level::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_upsert_document insert new document',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 7. Test fn_upsert_document: update existing document
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_file_path TEXT;
    v_metadata JSONB;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:upsert_1';

    IF v_document_id IS NULL THEN
        INSERT INTO doc.documents (
            file_path,
            content_hash,
            content,
            mime_type,
            permission_level,
            status,
            metadata
        ) VALUES (
            '/test/upsert_1',
            'doc_test:upsert_1',
            'upsert content v1',
            'text/plain',
            0,
            'PENDING',
            '{"v": 1}'::jsonb
        )
        RETURNING document_id INTO v_document_id;
    END IF;

    SELECT doc.fn_upsert_document(
        '/test/upsert_1_updated',
        'doc_test:upsert_1',
        'upsert content v2',
        'text/plain',
        10,
        '{"v": 2}'::jsonb
    )
    INTO v_document_id;

    SELECT
        file_path,
        metadata
    INTO v_file_path, v_metadata
    FROM doc.documents
    WHERE document_id = v_document_id;

    PERFORM pg_temp.test_assert(
        'fn_upsert_document updates existing document',
        v_file_path = '/test/upsert_1_updated'
        AND v_metadata->>'v' = '2',
        'file_path=' || COALESCE(v_file_path, 'null') || ', metadata=' || COALESCE(v_metadata::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_upsert_document updates existing document',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 8. Test fn_upsert_document permission propagation to chunks
-- NOTE:
-- Current function has a bug: v_permission_level does not exist.
-- This test is written for the intended corrected behavior.
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_chunk_id BIGINT;
    v_chunk_permission INT;
    v_close_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:upsert_1';

    IF v_document_id IS NULL THEN
        INSERT INTO doc.documents (
            file_path,
            content_hash,
            content,
            mime_type,
            permission_level,
            status,
            metadata
        ) VALUES (
            '/test/upsert_1',
            'doc_test:upsert_1',
            'upsert content',
            'text/plain',
            0,
            'PENDING',
            '{}'::jsonb
        )
        RETURNING document_id INTO v_document_id;
    END IF;

    UPDATE doc.documents
    SET permission_level = 0
    WHERE document_id = v_document_id;

    DELETE FROM doc.chunks
    WHERE document_id = v_document_id
      AND chunk_index = 0;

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
    ) VALUES (
        v_document_id,
        NULL,
        0,
        'upsert permission propagation chunk',
        v_close_vector,
        0,
        10,
        0,
        '{"scope": "doc_test", "case": "upsert_permission"}'::jsonb
    )
    RETURNING chunk_id INTO v_chunk_id;

    PERFORM doc.fn_upsert_document(
        '/test/upsert_1_updated',
        'doc_test:upsert_1',
        'upsert content v2',
        'text/plain',
        10,
        '{"v": 2}'::jsonb
    );

    SELECT permission_level
    INTO v_chunk_permission
    FROM doc.chunks
    WHERE chunk_id = v_chunk_id;

    PERFORM pg_temp.test_assert(
        'fn_upsert_document syncs chunk permission on document permission increase',
        v_chunk_permission = 10,
        'chunk_permission=' || COALESCE(v_chunk_permission::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_upsert_document syncs chunk permission on document permission increase',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 9. Test fn_update_document_status
-- NOTE:
-- If current schema has no total_chunked_number, this test fails.
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_status TEXT;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:search_public';

    PERFORM doc.fn_update_document_status(
        v_document_id,
        'PROCESSED',
        3
    );

    SELECT status
    INTO v_status
    FROM doc.documents
    WHERE document_id = v_document_id;

    PERFORM pg_temp.test_assert(
        'fn_update_document_status updates document status',
        v_status = 'PROCESSED',
        'status=' || COALESCE(v_status, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_update_document_status updates document status',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 10. Test fn_bulk_create_chunks
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_far_vector vector := (ARRAY[1.0::float8] || array_fill(0.0::float8, ARRAY[767]))::vector;
    v_chunks JSONB;
    v_count INT;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:bulk_doc';

    DELETE FROM doc.chunks
    WHERE document_id = v_document_id;

    v_chunks := jsonb_build_array(
        jsonb_build_object(
            'document_id', v_document_id,
            'parent_chunk_id', NULL,
            'chunk_index', 0,
            'chunk_content', 'bulk chunk 0',
            'chunk_vector', v_far_vector::TEXT,
            'start_char', 0,
            'end_char', 10,
            'permission_level', 30,
            'metadata', '{"scope": "doc_test", "case": "bulk"}'::jsonb
        ),
        jsonb_build_object(
            'document_id', v_document_id,
            'parent_chunk_id', NULL,
            'chunk_index', 1,
            'chunk_content', 'bulk chunk 1',
            'chunk_vector', v_far_vector::TEXT,
            'start_char', 11,
            'end_char', 20,
            'permission_level', 30,
            'metadata', '{"scope": "doc_test", "case": "bulk"}'::jsonb
        )
    );

    PERFORM doc.fn_bulk_create_chunks(v_chunks);

    SELECT count(*)
    INTO v_count
    FROM doc.chunks
    WHERE document_id = v_document_id;

    PERFORM pg_temp.test_assert(
        'fn_bulk_create_chunks inserts two chunks',
        v_count = 2,
        'chunk_count=' || COALESCE(v_count::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_bulk_create_chunks inserts two chunks',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 11. Test fn_bulk_create_chunks duplicate chunk_index
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_far_vector vector := (ARRAY[1.0::float8] || array_fill(0.0::float8, ARRAY[767]))::vector;
    v_chunks JSONB;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:bulk_doc';

    DELETE FROM doc.chunks
    WHERE document_id = v_document_id;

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
    ) VALUES (
        v_document_id,
        NULL,
        0,
        'existing chunk',
        v_far_vector,
        0,
        10,
        30,
        '{"scope": "doc_test", "case": "bulk_duplicate"}'::jsonb
    );

    v_chunks := jsonb_build_array(
        jsonb_build_object(
            'document_id', v_document_id,
            'parent_chunk_id', NULL,
            'chunk_index', 0,
            'chunk_content', 'duplicate chunk',
            'chunk_vector', v_far_vector::TEXT,
            'start_char', 0,
            'end_char', 10,
            'permission_level', 30,
            'metadata', '{"scope": "doc_test", "case": "bulk_duplicate"}'::jsonb
        )
    );

    BEGIN
        PERFORM doc.fn_bulk_create_chunks(v_chunks);

        PERFORM pg_temp.test_assert(
            'fn_bulk_create_chunks raises unique violation on duplicate chunk_index',
            FALSE,
            'No exception was raised.'
        );

    EXCEPTION
        WHEN unique_violation THEN
            PERFORM pg_temp.test_assert(
                'fn_bulk_create_chunks raises unique violation on duplicate chunk_index',
                TRUE,
                NULL
            );

        WHEN others THEN
            PERFORM pg_temp.test_assert(
                'fn_bulk_create_chunks raises unique violation on duplicate chunk_index',
                FALSE,
                'Unexpected error: ' || SQLERRM
            );
    END;

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_bulk_create_chunks raises unique violation on duplicate chunk_index',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 12. Test fn_get_next_chunks
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_indexes INT[];
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:seq_doc';

    SELECT array_agg(chunk_index ORDER BY chunk_index)
    INTO v_indexes
    FROM doc.fn_get_next_chunks(
        v_document_id,
        1,
        2,
        999
    );

    PERFORM pg_temp.test_assert(
        'fn_get_next_chunks returns chunk indexes 2 and 3',
        v_indexes = ARRAY[2, 3],
        'indexes=' || COALESCE(v_indexes::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_get_next_chunks returns chunk indexes 2 and 3',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 13. Test fn_get_prev_chunks
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_indexes INT[];
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:seq_doc';

    SELECT array_agg(chunk_index ORDER BY chunk_index)
    INTO v_indexes
    FROM doc.fn_get_prev_chunks(
        v_document_id,
        3,
        2,
        999
    );

    PERFORM pg_temp.test_assert(
        'fn_get_prev_chunks returns chunk indexes 1 and 2',
        v_indexes = ARRAY[1, 2],
        'indexes=' || COALESCE(v_indexes::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_get_prev_chunks returns chunk indexes 1 and 2',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 14. Test fn_delete_document cascade
-- ============================================================

DO $$
DECLARE
    v_document_id BIGINT;
    v_chunk_id BIGINT;
    v_document_count INT;
    v_chunk_count INT;
    v_far_vector vector := (ARRAY[1.0::float8] || array_fill(0.0::float8, ARRAY[767]))::vector;
BEGIN
    SELECT document_id
    INTO v_document_id
    FROM doc.documents
    WHERE content_hash = 'doc_test:delete_doc';

    DELETE FROM doc.chunks
    WHERE document_id = v_document_id;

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
    ) VALUES (
        v_document_id,
        NULL,
        0,
        'delete cascade chunk',
        v_far_vector,
        0,
        10,
        0,
        '{"scope": "doc_test", "case": "delete"}'::jsonb
    )
    RETURNING chunk_id INTO v_chunk_id;

    PERFORM doc.fn_delete_document(v_document_id);

    SELECT count(*)
    INTO v_document_count
    FROM doc.documents
    WHERE document_id = v_document_id;

    SELECT count(*)
    INTO v_chunk_count
    FROM doc.chunks
    WHERE chunk_id = v_chunk_id;

    PERFORM pg_temp.test_assert(
        'fn_delete_document deletes document and cascades chunks',
        v_document_count = 0 AND v_chunk_count = 0,
        'document_count=' || v_document_count::TEXT || ', chunk_count=' || v_chunk_count::TEXT
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'fn_delete_document deletes document and cascades chunks',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 15. Test fn_search_similar_chunks: permission level 0
-- ============================================================

DO $$
DECLARE
    v_query_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
    v_result_ids BIGINT[];
    v_public_close BIGINT;
    v_public_internal BIGINT;
    v_internal_close BIGINT;
    v_confidential_close BIGINT;
    v_pending_close BIGINT;
    v_test_visible_count INT;
BEGIN
    SELECT chunk_id INTO v_public_close
    FROM test_search_chunks
    WHERE label = 'public_close';

    SELECT chunk_id INTO v_public_internal
    FROM test_search_chunks
    WHERE label = 'public_internal';

    SELECT chunk_id INTO v_internal_close
    FROM test_search_chunks
    WHERE label = 'internal_close';

    SELECT chunk_id INTO v_confidential_close
    FROM test_search_chunks
    WHERE label = 'confidential_close';

    SELECT chunk_id INTO v_pending_close
    FROM test_search_chunks
    WHERE label = 'pending_close';

    SELECT COALESCE(array_agg(chunk_id), ARRAY[]::BIGINT[])
    INTO v_result_ids
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        0,
        1000,
        0.7
    );

    SELECT count(*)
    INTO v_test_visible_count
    FROM test_search_chunks
    WHERE chunk_id = ANY(v_result_ids);

    PERFORM pg_temp.test_assert(
        'search user 0: only one test chunk should be visible',
        v_test_visible_count = 1,
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 0: includes public_close',
        v_public_close IS NOT NULL AND v_result_ids @> ARRAY[v_public_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 0: excludes public_internal because chunk permission is 10',
        v_public_internal IS NULL OR NOT (v_result_ids @> ARRAY[v_public_internal]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 0: excludes internal_close',
        v_internal_close IS NULL OR NOT (v_result_ids @> ARRAY[v_internal_close]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 0: excludes confidential_close',
        v_confidential_close IS NULL OR NOT (v_result_ids @> ARRAY[v_confidential_close]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 0: excludes pending_close because document is not PROCESSED',
        v_pending_close IS NULL OR NOT (v_result_ids @> ARRAY[v_pending_close]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'search user 0 permission tests',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 16. Test fn_search_similar_chunks: permission level 10
-- ============================================================

DO $$
DECLARE
    v_query_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
    v_result_ids BIGINT[];
    v_public_close BIGINT;
    v_public_internal BIGINT;
    v_internal_close BIGINT;
    v_confidential_close BIGINT;
    v_test_visible_count INT;
BEGIN
    SELECT chunk_id INTO v_public_close
    FROM test_search_chunks
    WHERE label = 'public_close';

    SELECT chunk_id INTO v_public_internal
    FROM test_search_chunks
    WHERE label = 'public_internal';

    SELECT chunk_id INTO v_internal_close
    FROM test_search_chunks
    WHERE label = 'internal_close';

    SELECT chunk_id INTO v_confidential_close
    FROM test_search_chunks
    WHERE label = 'confidential_close';

    SELECT COALESCE(array_agg(chunk_id), ARRAY[]::BIGINT[])
    INTO v_result_ids
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        10,
        1000,
        0.7
    );

    SELECT count(*)
    INTO v_test_visible_count
    FROM test_search_chunks
    WHERE chunk_id = ANY(v_result_ids);

    PERFORM pg_temp.test_assert(
        'search user 10: three test chunks should be visible',
        v_test_visible_count = 3,
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 10: includes public_close',
        v_public_close IS NOT NULL AND v_result_ids @> ARRAY[v_public_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 10: includes public_internal',
        v_public_internal IS NOT NULL AND v_result_ids @> ARRAY[v_public_internal],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 10: includes internal_close',
        v_internal_close IS NOT NULL AND v_result_ids @> ARRAY[v_internal_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search user 10: excludes confidential_close',
        v_confidential_close IS NULL OR NOT (v_result_ids @> ARRAY[v_confidential_close]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'search user 10 permission tests',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 17. Test fn_search_similar_chunks: admin permission level 999
-- ============================================================

DO $$
DECLARE
    v_query_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
    v_result_ids BIGINT[];
    v_public_close BIGINT;
    v_public_internal BIGINT;
    v_internal_close BIGINT;
    v_confidential_close BIGINT;
    v_pending_close BIGINT;
    v_test_visible_count INT;
BEGIN
    SELECT chunk_id INTO v_public_close
    FROM test_search_chunks
    WHERE label = 'public_close';

    SELECT chunk_id INTO v_public_internal
    FROM test_search_chunks
    WHERE label = 'public_internal';

    SELECT chunk_id INTO v_internal_close
    FROM test_search_chunks
    WHERE label = 'internal_close';

    SELECT chunk_id INTO v_confidential_close
    FROM test_search_chunks
    WHERE label = 'confidential_close';

    SELECT chunk_id INTO v_pending_close
    FROM test_search_chunks
    WHERE label = 'pending_close';

    SELECT COALESCE(array_agg(chunk_id), ARRAY[]::BIGINT[])
    INTO v_result_ids
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        999,
        1000,
        0.7
    );

    SELECT count(*)
    INTO v_test_visible_count
    FROM test_search_chunks
    WHERE chunk_id = ANY(v_result_ids);

    PERFORM pg_temp.test_assert(
        'search admin 999: four close PROCESSED test chunks should be visible',
        v_test_visible_count = 4,
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search admin 999: includes public_close',
        v_public_close IS NOT NULL AND v_result_ids @> ARRAY[v_public_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search admin 999: includes public_internal',
        v_public_internal IS NOT NULL AND v_result_ids @> ARRAY[v_public_internal],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search admin 999: includes internal_close',
        v_internal_close IS NOT NULL AND v_result_ids @> ARRAY[v_internal_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search admin 999: includes confidential_close',
        v_confidential_close IS NOT NULL AND v_result_ids @> ARRAY[v_confidential_close],
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

    PERFORM pg_temp.test_assert(
        'search admin 999: excludes pending_close because document is not PROCESSED',
        v_pending_close IS NULL OR NOT (v_result_ids @> ARRAY[v_pending_close]),
        'test_visible_count=' || COALESCE(v_test_visible_count::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'search admin 999 permission tests',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 18. Test fn_search_similar_chunks: similarity threshold
-- ============================================================

DO $$
DECLARE
    v_query_vector vector := array_fill(1.0::float8, ARRAY[768])::vector;
    v_result_ids BIGINT[];
    v_public_far BIGINT;
    v_public_close BIGINT;
    v_similarity FLOAT;
BEGIN
    SELECT chunk_id INTO v_public_far
    FROM test_search_chunks
    WHERE label = 'public_far';

    SELECT chunk_id INTO v_public_close
    FROM test_search_chunks
    WHERE label = 'public_close';

    -- With threshold 0.7, far chunk should be excluded.
    SELECT COALESCE(array_agg(chunk_id), ARRAY[]::BIGINT[])
    INTO v_result_ids
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        0,
        1000,
        0.7
    );

    PERFORM pg_temp.test_assert(
        'search threshold 0.7 excludes public_far',
        v_public_far IS NULL OR NOT (v_result_ids @> ARRAY[v_public_far]),
        'result_count=' || COALESCE(array_length(v_result_ids, 1)::TEXT, '0')
    );

    -- With threshold 0.0, far chunk should be included in a small test database.
    SELECT COALESCE(array_agg(chunk_id), ARRAY[]::BIGINT[])
    INTO v_result_ids
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        0,
        1000,
        0.0
    );

    PERFORM pg_temp.test_assert(
        'search threshold 0.0 includes public_far',
        v_public_far IS NOT NULL AND v_result_ids @> ARRAY[v_public_far],
        'result_count=' || COALESCE(array_length(v_result_ids, 1)::TEXT, '0')
    );

    -- Similarity value for identical/close vector should be almost 1.
    SELECT similarity
    INTO v_similarity
    FROM doc.fn_search_similar_chunks(
        v_query_vector,
        0,
        1000,
        0.0
    )
    WHERE chunk_id = v_public_close
    LIMIT 1;

    PERFORM pg_temp.test_assert(
        'search similarity for close chunk is approximately 1',
        v_similarity BETWEEN 0.9999 AND 1.0001,
        'similarity=' || COALESCE(v_similarity::TEXT, 'null')
    );

EXCEPTION
    WHEN others THEN
        PERFORM pg_temp.test_assert(
            'search similarity threshold tests',
            FALSE,
            SQLERRM
        );
END;
$$;

-- ============================================================
-- 19. Cleanup business test data
-- ============================================================

DELETE FROM doc.documents
WHERE content_hash LIKE 'doc_test:%';

-- ============================================================
-- 20. Print test summary
-- ============================================================

DO $$
DECLARE
    v_total INT;
    v_passed INT;
    v_failed INT;
    rec RECORD;
BEGIN
    SELECT count(*) INTO v_total FROM test_results;
    SELECT count(*) INTO v_passed FROM test_results WHERE passed;
    v_failed := v_total - v_passed;

    RAISE NOTICE '==============================';
    RAISE NOTICE 'Test summary: total=%, passed=%, failed=%',
        v_total, v_passed, v_failed;
    RAISE NOTICE '==============================';

    FOR rec IN
        SELECT test_name, detail
        FROM test_results
        WHERE NOT passed
        ORDER BY id
    LOOP
        RAISE NOTICE 'FAILED TEST: % | detail: %',
            rec.test_name,
            COALESCE(rec.detail, '');
    END LOOP;

    IF v_failed > 0 THEN
        RAISE EXCEPTION '% test(s) failed. See NOTICE messages above.', v_failed;
    END IF;
END;
$$;

-- ============================================================
-- 21. Drop helper objects and commit
-- ============================================================

DROP TABLE IF EXISTS test_search_chunks;
DROP TABLE IF EXISTS test_results;

COMMIT;