from ollama import embeddings
from core.hash_function import sha256_hash
from adapters.embedder_adapter import EmbedderAdapter
from adapters.db_adapter import DBAdapter , DocumentStatus
from core.chunker import ChunkerProtocol, FixedSizeChunker
from adapters.minio_addapter import MinIOAdapter
from core.extractor import BaseExtractorHandler ,DocumentExtractor


class IngestionService:
    
    
    def __init__(
        self,
        chunker: ChunkerProtocol,
        embedder: EmbedderAdapter,
        db_adapter: DBAdapter,
        mino_adapter: MinIOAdapter,
        extractor_adapter: DocumentExtractor
    )-> None:
        self.chunker = chunker
        self.embedder = embedder
        self.db = db_adapter
        self.minio = mino_adapter
        self.extractor = extractor_adapter
    
    
    
    def ingestion_route(self, file_name: str , file_content: bytes , file_mime_type: str , file_permission: int =0) -> None:
        content_hash = sha256_hash(file_content)
        db_doc = self.db.get_document_by_hash(content_hash)
        file_minio_path = self.minio.generate_object_path(content_hash , file_name)
        
        if not db_doc:
            
            minio_file_status = self.minio.upload_raw_file(file_minio_path , file_content , file_mime_type)
            
            # main pipeline
            
            extracted_file = self.extractor.extract(file_bytes= file_content , file_name_or_ext= file_name , declared_mime= file_mime_type)
            
            doc_id = self.db.upsert_document(file_minio_path, content_hash , extracted_file.markdown_content ,
                                    file_mime_type , file_permission , extracted_file.metadata)            
            
            chunked_content = self.chunker.split_text(extracted_file.markdown_content)
            
            ready_chunk_list = []
            for chunk_index , chunk_content in chunked_content:
                d = {
                    "document_id": doc_id,
                    "parent_chunk_id": 100,
                    "chunk_index": chunk_index,
                    "chunk_content": chunk_content,
                    "chunk_vector": self.embedder.get_embedding(chunk_content),
                    "start_char": 1,
                    "end_char": 10,
                    "permission_level": file_permission,
                    "metadata": {}
                }
                ready_chunk_list.append(d)
                
            self.db.bulk_create_chunks(ready_chunk_list)
            
            
                
        else:
            doc_status = db_doc["status"]
            if doc_status == DocumentStatus.PENDING:
                pass
            elif doc_status == DocumentStatus.PROCESSED:
                pass
            elif doc_status == DocumentStatus.FAILED:
                extracted_file = self.extractor.extract(file_bytes= file_content , file_name_or_ext= file_name , declared_mime= file_mime_type)
                doc_id = self.db.upsert_document(file_minio_path, content_hash , extracted_file.markdown_content ,
                                                    file_mime_type , file_permission , extracted_file.metadata)            
                            
                chunked_content = self.chunker.split_text(extracted_file.markdown_content)
                
                ready_chunk_list = []
                for chunk_index , chunk_content in chunked_content:
                    d = {
                        "document_id": doc_id,
                        "parent_chunk_id": 100,
                        "chunk_index": chunk_index,
                        "chunk_content": chunk_content,
                        "chunk_vector": self.embedder.get_embedding(chunk_content),
                        "start_char": 1,
                        "end_char": 10,
                        "permission_level": file_permission,
                        "metadata": {}
                    }
                    ready_chunk_list.append(d)
                    
                self.db.bulk_create_chunks(ready_chunk_list)
                
                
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
        
        
        
if __name__ == "__main__":
    
    chunker = FixedSizeChunker()
    embedder = EmbedderAdapter()
    minio_a = MinIOAdapter()
    extractor = DocumentExtractor()
    db_a = DBAdapter()
    ingest_s = IngestionService(chunker , embedder,db_a,minio_a ,extractor)

    with open(file="/mnt/sam/Project/CORT-Engine/services/semantic_service/samples/ROLE_ CFO & BizOps Research Output.md",mode="rb") as f:
        
        file_byte = f.read()
        
        
        ingest_s.ingestion_route("research.md",file_byte,"text/markdown",0)
        
        