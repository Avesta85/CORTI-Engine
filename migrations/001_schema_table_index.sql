
CREATE EXTENSION IF NOT EXISTS vector;


-- documents schema
CREATE SCHEMA IF NOT EXISTS doc;

CREATE TABLE IF NOT EXISTS doc.documents (
    document_id BIGINT GENERATED ALWAYS AS IDENTITY,
    permission_level INT NOT NULL,
    total_chunked_number INT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB,
    
    CONSTRAINT pk_documents_document_id 
    	PRIMARY KEY (document_id)
);

CREATE INDEX IF NOT EXISTS idx_documents_permission_level
ON doc.documents (permission_level);

CREATE INDEX IF NOT EXISTS idx_documents_created_at
ON doc.documents (created_at);



-- graph schema 
CREATE SCHEMA IF NOT EXISTS graph;


CREATE TABLE IF NOT EXISTS graph.nodes (
	node_id BIGINT GENERATED ALWAYS AS IDENTITY,
	permission_level INT NOT NULL,
	document_id BIGINT NOT NULL,
	chunk_num INT NOT NULL ,
	chunk_content TEXT NOT NULL,
	chunk_vector VECTOR(768) NOT NULL,
	created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	
	CONSTRAINT pk_nodes_node_id
		PRIMARY KEY (node_id),
	
	CONSTRAINT fk_nodes_document_id
		FOREIGN KEY (document_id) REFERENCES 
			doc.documents(document_id) ON DELETE CASCADE 
);

CREATE INDEX IF NOT EXISTS idx_nodes_permission_level
ON graph.nodes (permission_level);

CREATE INDEX IF NOT EXISTS idx_nodes_document_id
ON graph.nodes (document_id);

CREATE INDEX IF NOT EXISTS idx_nodes_chunk_vector_hnsw 
ON graph.nodes
USING hnsw (chunk_vector vector_cosine_ops);



CREATE TABLE IF NOT EXISTS graph.edges(
	edge_id BIGINT GENERATED ALWAYS AS IDENTITY ,
	permission_level INT NOT NULL,
	source_node_id BIGINT NOT NULL,
	dest_node_id BIGINT NOT NULL,
	relation_type VARCHAR NOT NULL,
	weight FLOAT NOT NULL ,
	metadata JSONB ,
	created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	
	CONSTRAINT pk_edges_edge_id 
		PRIMARY KEY (edge_id),
	
	CONSTRAINT fk_edges_source_node_id 
		FOREIGN KEY (source_node_id) REFERENCES graph.nodes(node_id)
		ON DELETE CASCADE ,
	CONSTRAINT fk_edges_dest_node_id 
		FOREIGN KEY (dest_node_id) REFERENCES graph.nodes(node_id)
		ON DELETE CASCADE ,
	
	CONSTRAINT chk_edges_relation_type
		CHECK (relation_type IN ('next' , 'prev' , 'similar_to' ,'references'))
);

CREATE INDEX IF NOT EXISTS idx_edges_permission_level
ON graph.edges(permission_level);

CREATE INDEX IF NOT EXISTS idx_edges_created_at
ON graph.edges(created_at);

CREATE INDEX IF NOT EXISTS idx_edges_dest_node_id
ON graph.edges(dest_node_id);

CREATE INDEX IF NOT EXISTS idx_edges_source_node_id_relation_type
ON graph.edges(source_node_id, relation_type);


