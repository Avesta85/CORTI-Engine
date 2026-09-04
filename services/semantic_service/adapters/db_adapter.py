from enum import StrEnum
import os
import json
from griffe import Class
import psycopg2
from typing import List, Dict,Any

from sqlalchemy import false


class DocumentStatus(StrEnum):
    PENDING = "PENDING"
    FAILED = "FAILED"
    PROCESSED = "PROCESSED"
    

class DBAdapter:
    def __init__(self, db_url: str | None = None) -> None:
        #self.db_url = db_url or os.getenv("DATABASE_URL")
        self.db_url = db_url or os.getenv("DATABASE_URL")
        
    def _get_connection(self):
        return psycopg2.connect(self.db_url)
    
    def get_document_by_hash(self, content_hash: str) ->dict[str , Any]:
        query = "SELECT * FROM doc.fn_get_document_by_hash(%s);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query , (content_hash ,))
                row = cur.fetchone()
                if not row:
                    return {}
                return {
                    "document_id": row[0],
                    "file_path": row[1],
                    "status": row[2],
                    "permission_level": row[3],
                    "metadata": row[4]
                }
                
    def upsert_document (
        self,
        file_path : str,
        content_hash: str,
        content: str,
        mime_type: str,
        permission_level: int = 0,
        metadata: dict[str,Any] | None = None
    )-> int:
        
        query = "SELECT doc.fn_upsert_document(%s, %s, %s, %s, %s, %s::jsonb);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    query ,
                    (
                        file_path,
                        content_hash,
                        content,
                        mime_type,
                        permission_level,
                        json.dumps(metadata or {})
                    ),
                )
                doc_id = cur.fetchone()[0]
                conn.commit()
                return doc_id
    
    def update_document_status(
        self, document_id:int, status: str , total_chunked_number:int = 0
    )->None:
        
        query = "SELECT doc.fn_update_document_status(%s, %s)"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (document_id , status))
                conn.commit()
                
        
    def bulk_create_chunks(self, chunks_data: List[Dict[str,Any]])->None:
        query = "SELECT doc.fn_bulk_create_chunks(%s::jsonb);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (json.dumps(chunks_data),))
                conn.commit()
    
    def search_similar_chunks(
        self,
        query_vector: List[float],
        user_permission_level: int = 0,
        limit: int = 5,
        similarity_threshold: float = 0.7
    )-> List[Dict[str, Any]]:
        query = "SELECT * FROM doc.fn_search_similar_chunks(%s::vector, %s, %s, %s);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    query,
                    (
                        str(query_vector),
                        user_permission_level,
                        limit,
                        similarity_threshold,
                    ),
                )
                rows = cur.fetchall()
                return [
                    {
                        "chunk_id": row[0],
                        "document_id": row[1],
                        "parent_chunk_id": row[2],
                        "chunk_index": row[3],
                        "similarity": row[4],
                        "content": row[5],
                        "start_char": row[6],
                        "end_char": row[7],
                        "chunk_metadata": row[8],
                        "doc_metadata": row[9],
                    }
                    for row in rows
                ]
                
    def get_next_chunks(
        self, document_id: int, chunk_index: int, number: int = 1, permission_level: int = 0
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM doc.fn_get_next_chunks(%s, %s, %s, %s);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (document_id, chunk_index, number, permission_level))
                rows = cur.fetchall()
                return [
                    {
                        "chunk_id": r[0],
                        "chunk_index": r[1],
                        "chunk_content": r[2],
                        "start_char": r[3],
                        "end_char": r[4],
                    }
                    for r in rows
                ]

    def get_prev_chunks(
        self, document_id: int, chunk_index: int, number: int = 1, permission_level: int = 0
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM doc.fn_get_prev_chunks(%s, %s, %s, %s);"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (document_id, chunk_index, number, permission_level))
                rows = cur.fetchall()
                return [
                    {
                        "chunk_id": r[0],
                        "chunk_index": r[1],
                        "chunk_content": r[2],
                        "start_char": r[3],
                        "end_char": r[4],
                    }
                    for r in rows
                ]
        