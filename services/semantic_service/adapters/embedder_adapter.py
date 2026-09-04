import os

import requests


class EmbedderAdapter:
    def __init__(self, host: str | None = None , model_name: str = "nomic-embed-text") -> None:
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model_name = model_name
        self.ollama_endpoint = f"{self.host.rstrip('/')}/api/embeddings"
                
    def _send_to_endpoint_ollama(self, text):
        
        s_payload = {
            "model": self.model_name ,
            "prompt": text
        }
        
        try:
            response = requests.post(self.ollama_endpoint , json= s_payload , timeout=15)
            response.raise_for_status()
            
            data = response.json()
            return data.get("embedding", [])
        except requests.RequestException as e :
            raise RuntimeError(f"Embedder error (send to ollama endpoint){e}")
        
    def get_embedding(self, text: str) -> list[float]:
        if not text or not text.strip():
            return []
        
        
        return self._send_to_endpoint_ollama(text=text)
                
    def get_embedding_batch(self, texts: list[str])-> list[list[float]]:
        
        return [self.get_embedding(text) for text in texts if text.strip()]
    
    
    
if __name__ == "__main__":
    
    emd = EmbedderAdapter()
    
    print(emd.get_embedding("hello"))