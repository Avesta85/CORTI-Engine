CREATE OR REPLACE FUNCTION doc.fn_insert_document(
    p_permission_level INT,
    p_total_chunked_number INT,
    p_metadata JSONB DEFAULT '{}'::jsonb
)
RETURNS BIGINT
LANGUAGE plpgsql
AS $$
DECLARE 
    v_document_id BIGINT;
BEGIN
    INSERT INTO doc.documents (
        permission_level,
        total_chunked_number,
        metadata
    )
    VALUES (
        p_permission_level,
        p_total_chunked_number,
        COALESCE(p_metadata , '{}'::jsonb)
    )
    RETURNING document_id INTO v_document_id;

    RETURN v_document_id;
END;
$$;



CREATE OR REPLACE FUNCTION graph.fn_insert_nodes_batch(
	p_nodes JSONB
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
	INSERT INTO graph.nodes (
		document_id,
		chunk_num,
		chunk_content,
		chunk_vector,
		permission_level
	)
	SELECT
		(item->>'document_id')::BIGINT ,
		(item->>'chunk_num')::INT,
		(item->>'chunk_content')::TEXT,
		(item->>'chunk_vector')::VECTOR(768),
		(item->>'permission_level')::INT
	FROM jsonb_array_elements(p_nodes) AS item;
END;
$$;


CREATE OR REPLACE FUNCTION graph.fn_search_similar_nodes(
	p_query_vector VECTOR(768),
	p_user_permission INT,
	p_top_k INT DEFAULT NULL,
	p_top_percent FLOAT DEFAULT NULL,
	p_top_percent_threshold FLOAT DEFAULT NULL
)
RETURNS TABLE (
	node_id BIGINT,
	document_id BIGINT,
	chunk_num INT,
	chunk_content TEXT,
	distance FLOAT
)
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
	v_limit INT;
	v_filtered_count BIGINT;
BEGIN
	IF (p_top_k IS NOT NULL AND 
	   	(p_top_percent IS NOT NULL OR p_top_percent_threshold IS NOT NULL)) AND 
		(p_top_percent IS NULL AND p_top_percent_threshold IS NOT NULL) THEN
		RAISE EXCEPTION 'invalid parameter combination'
			USING ERRCODE = 'invalid_parameter_value';
	END IF;
	
	IF p_top_percent IS NOT NULL AND (p_top_percent <=0 OR p_top_percent > 1.0) THEN
		RAISE EXCEPTION 'invalid top_percent range it must in (0 , 1]'
			USING ERRCODE ='invalid_parameter_value';
	END IF;
	
	IF p_top_percent IS NOT NULL THEN
		SELECT COUNT(*)
		INTO v_filtered_count
		FROM graph.nodes n 
		WHERE  (n.permission_level <= p_user_permission OR p_user_permission = 0)
				AND (p_top_percent_threshold IS NULL OR (n.chunk_vector <=> p_query_vector) <= p_top_percent_threshold);
		
		IF v_filtered_count = 0 THEN
			v_limit := 0;
		ELSE
			v_limit := CEIL(v_filtered_count * p_top_percent)::INT;
		END IF;

	ELSIF p_top_k IS NOT NULL THEN
		v_limit := p_top_k;
	ELSE
		v_limit := 5 -- defualt value
	END IF

	IF v_limit = 0 THEN
		RETURN;
	END IF;

	RETURN QUERY
	SELECT
		n.node_id,
		n.document_id,
		n.chunk_num,
		n.chunk_content,
		(n.chunk_vector <=> p_query_vector)::FLOAT AS distance
	FROM graph.nodes n
	WHERE (n.permission_level <= p_user_permission OR p_user_permission = 0)
			AND (p_top_percent_threshold IS NULL OR (n.chunk_vector <=> p_query_vector)<= p_top_percent_threshold)
	ORDER BY n.chunk_vector <=> p_query_vector ASC
	LIMIT v_limit;
	
END;
$$;

CREATE OR REPLACE FUNCTION graph.fn_insert_edge(
    p_permission_level INT,
    p_source_node_id BIGINT,
    p_dest_node_id BIGINT,
    p_relation_type VARCHAR,
    p_weight FLOAT DEFAULT 1.0,
    p_metadata JSONB DEFAULT '{}'::jsonb
)
RETURNS BIGINT
LANGUAGE plpgsql
AS $$
DECLARE
    v_edge_id BIGINT;
BEGIN
    INSERT INTO graph.edges (
        permission_level,
        source_node_id,
        dest_node_id,
        relation_type,
        weight,
        metadata
    )
    VALUES (
        p_permission_level,
        p_source_node_id,
        p_dest_node_id,
        p_relation_type,
        p_weight,
        p_metadata
    )
    RETURNING edge_id INTO v_edge_id;

    RETURN v_edge_id;
END;
$$;

CREATE OR REPLACE FUNCTION graph.fn_insert_edges_batch(
    p_edges JSONB
)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO graph.edges (
        permission_level,
        source_node_id,
        dest_node_id,
        relation_type,
        weight,
        metadata
    )
    SELECT 
        (item->>'permission_level')::INT,
        (item->>'source_node_id')::BIGINT,
        (item->>'dest_node_id')::BIGINT,
        (item->>'relation_type')::VARCHAR,
        COALESCE((item->>'weight')::FLOAT, 1.0),
        COALESCE((item->'metadata')::JSONB, '{}'::jsonb)
    FROM jsonb_array_elements(p_edges) AS item;
END;
$$;


