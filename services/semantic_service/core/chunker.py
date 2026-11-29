from typing import Protocol , runtime_checkable


@runtime_checkable
class ChunkerProtocol(Protocol):
    
    def split_text(self, text:str) -> list[dict]:
        ...
    

class FixedSizeChunker:
    
    def __init__(self,
                 chunk_size: int = 512,
                 chunk_overlap: int = 64,
                 ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        
    def split_text(self, text: str) -> list[dict]:
        if not text or not text.strip():
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        chunk_num = 0
        
        while start < text_len :
            end = min(start + self.chunk_size, text_len)
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunks.append({
                    "chunk_num": chunk_num,
                    "content": chunk_text,
                    "start_char": start,
                    "end_char": end,
                })
                chunk_num +=1
                
            start += (self.chunk_size - self.chunk_overlap)
        
        return chunks
            
            
        