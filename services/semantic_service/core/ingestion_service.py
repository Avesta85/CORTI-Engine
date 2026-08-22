from ast import Pass, Tuple
from site import abs_paths

from ollama import embeddings
from hash_function import sha256_hash
from adapters.embedder_adapter import EmbedderAdapter
from adapters.db_adapter import DBAdapter , DocumentStatus
from core.chunker import ChunkerProtocol
from adapters.minio_addapter import MinIOAdapter
from services.semantic_service.adapters import minio_addapter



class IngestionService:
    
    
    def __init__(
        self,
        chunker: ChunkerProtocol,
        embedder: EmbedderAdapter,
        db_adapter: DBAdapter,
        mino_adapter: MinIOAdapter
    )-> None:
        self.chunker = chunker
        self.embedder = embedder
        self.db = db_adapter
        self.minio = mino_adapter
    
    
    
    def ingestion_route(self, file_name: str , file_content: bytes , file_mime_type: str , file_permission: int =0) -> tuple:
        content_hash = sha256_hash(file_content)
        db_doc = self.db.get_document_by_hash(content_hash)
        
        
        if not db_doc:
            file_minio_path = self.minio.generate_object_path(content_hash , file_name)
            minio_file_status = self.minio.upload_raw_file(file_minio_path , file_content , file_mime_type)
            
            # main pipeline
                
        else:
            doc_status = db_doc["status"]
            if doc_status == DocumentStatus.PENDING:
                pass
            elif doc_status == DocumentStatus.PROCESSED:
                pass
            elif doc_status == DocumentStatus.FAILED:
                #main pipline
                
                
    def _process_document(self, raw_content: str) -> list[dict]:
        
        if not raw_content or not raw_content.strip():
            print("empty doc")
            return []
        
        chunks = self.chunker.split_text(raw_content)
        if not chunks:
            print("empty chunk")
            return []
        
        texts_to_embed = [c["content"] for c in chunks]
        embeddings = self.embedder.get_embedding_batch(texts_to_embed)
        
        return [
            {
                "chunk_num": chunk["chunk_num"],
                "content": chunk["content"],
                "vector": vector,
            }
            for chunk , vector in zip(chunks, embeddings)
        ]