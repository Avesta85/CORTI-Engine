from contextlib import contextmanager
from enum import StrEnum
import os
from typing import Generator
import psycopg
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool
from pgvector.psycopg import register_vector
from typing import Any
from psycopg.types.json import Jsonb
from dataclasses import dataclass, field


class DB_DocumentStatus(StrEnum):
    PENDING = "PENDING"
    FAILED = "FAILED"
    PROCESSED = "PROCESSED"
    

@dataclass(slots=True)
class DB_DocumentRecord:
    document_id: int
    file_path: str
    status: DB_DocumentStatus | str
    permission_level: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    


@dataclass(slots=True)
class DB_ChunkSearchResult:
    chunk_id: int
    document_id: int
    parent_chunk_id: int | None
    chunk_index: int
    similarity: float
    content: str
    start_char: int | None
    end_char: int | None
    chunk_metadata: dict[str, Any] = field(default_factory=dict)
    doc_metadata: dict[str, Any] = field(default_factory=dict)
    
    
@dataclass(slots=True)
class DB_ChunkNeighbor:
    
    chunk_id: int
    chunk_index: int
    chunk_content: str
    start_char: int | None
    end_char: int | None
class DBAdapter:
    
    
    _SQL_GET_DOC_BY_HASH = "SELECT * FROM doc.fn_get_document_by_hash(%s);"
    _SQL_UPSERT_DOC = "SELECT doc.fn_upsert_document(%s, %s, %s, %s, %s, %s);"
    _SQL_UPDATE_STATUS = "SELECT doc.fn_update_document_status(%s, %s);"
    _SQL_BULK_CHUNKS = "SELECT doc.fn_bulk_create_chunks(%s);"
    _SQL_SEARCH_SIMILAR = "SELECT * FROM doc.fn_search_similar_chunks(%s, %s, %s, %s);"
    _SQL_GET_NEXT_CHUNKS = "SELECT * FROM doc.fn_get_next_chunks(%s, %s, %s, %s);"
    _SQL_GET_PREV_CHUNKS = "SELECT * FROM doc.fn_get_prev_chunks(%s, %s, %s, %s);"
    _SQL_DELETE_DOC = "SELECT doc.fn_delete_document(%s);"
    
    
    def __init__(
        self,
        db_url: str | None = None,
        min_conns: int=2 ,
        max_conns: int=10
    )->None:
        
        self.db_url = db_url or os.getenv("DATABASE_URL") or self._build_dsn_from_env()
        
        if not self.db_url:
            raise ValueError("Database connection URL must be provided.")
        
        self._pool = ConnectionPool(
            conninfo= self.db_url,
            min_size= min_conns,
            max_size= max_conns,
            configure= self._configure_connection,
            open =True
        )
    
    @staticmethod
    def _build_dsn_from_env() -> str:

        user = os.getenv("DB_USER", "postgres")
        password = os.getenv("DB_PASSWORD", "")
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "5432")
        db_name = os.getenv("DB_NAME", "postgres")

        if not password:
            raise ValueError("DB_PASSWORD is missing in the environment.")

        return f"postgresql://{user}:{password}@{host}:{port}/{db_name}"
    
    @staticmethod
    def _configure_connection(conn: psycopg.Connection)->None:
        
        register_vector(conn)
        
    @contextmanager
    def _get_connection(self)-> Generator[psycopg.Connection,None,None]:
        with self._pool.connection() as conn:
            yield conn
    
    def close(self)->None:
        self._pool.close()
    
    
    
    def get_document_by_hash(self,content_hash: str)-> DB_DocumentRecord|None:
        
        with self._get_connection() as conn:
            
            with conn.cursor(row_factory=class_row(DB_DocumentRecord)) as cur:
                cur.execute(self._SQL_GET_DOC_BY_HASH , (content_hash,))
                
                
                return cur.fetchone()
    
    def upsert_document(
        self,
        file_path:str,
        content_hash: str,
        content: str,
        mime_type: str,
        permission_level: int = 0,
        metadata: dict[str,Any]|None = None
        )->int:
    
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(self._SQL_UPSERT_DOC,(
                            file_path,
                            content_hash,
                            content,
                            mime_type,
                            permission_level,
                            Jsonb(metadata or {})
                            ),
                        )
                result = cur.fetchone()
                if result is None:
                    raise RuntimeError("Failed to retrieve document_id from upsert.")
                
                return result[0]
            
            
    def update_document_status(self, document_id: int , status: str) ->None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(self._SQL_UPDATE_STATUS,(document_id , status))
                
                
    def bulk_create_chunks(self, chunks_data: list[dict[str, Any]])->None:
        
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                
                cur.execute(self._SQL_BULK_CHUNKS, (Jsonb(chunks_data),))
                
                
    def search_similar_chunks(
        self,
        query_vector: list[float],
        user_permission_level: int = 0,
        limit: int = 5,
        similarity_treshold: float = 0.7
    )-> list[DB_ChunkSearchResult]:
        
        with self._get_connection() as conn:
            with conn.cursor(row_factory=class_row(DB_ChunkSearchResult)) as cur:
                
                cur.execute( self._SQL_SEARCH_SIMILAR , (
                    query_vector,
                    user_permission_level,
                    limit,
                    similarity_treshold
                    ),
                )
                
                return cur.fetchall()

    def get_next_chunks(
        self,
        document_id: int,
        chunk_index: int,
        number: int = 1,
        permission_level: int = 0
    ) -> list[DB_ChunkNeighbor]:
        with self._get_connection() as conn:
            with conn.cursor(row_factory=class_row(DB_ChunkNeighbor)) as cur:
                cur.execute(
                    self._SQL_GET_NEXT_CHUNKS,
                    (document_id, chunk_index, number, permission_level)
                )
                return cur.fetchall()

    def get_prev_chunks(
        self,
        document_id: int,
        chunk_index: int,
        number: int = 1,
        permission_level: int = 0
    ) -> list[DB_ChunkNeighbor]:
        with self._get_connection() as conn:
            with conn.cursor(row_factory=class_row(DB_ChunkNeighbor)) as cur:
                cur.execute(
                    self._SQL_GET_PREV_CHUNKS,
                    (document_id, chunk_index, number, permission_level)
                )
                return cur.fetchall()

    def delete_document(self, document_id: int) -> None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(self._SQL_DELETE_DOC, (document_id,))
                
                

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    

    adapter = DBAdapter()
    print("Connection pool created.")
    adapter.close()