from ollama import embeddings

from adapters.embedder_adapter import EmbedderAdapter
from core.chunker import ChunkerProtocol



class IngestionService:
    
    
    def __init__(
        self,
        chunker: ChunkerProtocol,
        embedder: EmbedderAdapter
    )-> None:
        self.chunker = chunker
        self.embedder = embedder
        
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