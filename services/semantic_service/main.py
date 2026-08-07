import sys
import os

from networkx import display

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_GEN = os.path.abspath(os.path.join(CURRENT_DIR, "..", "..", "pkg", "gen", "python"))


GEN_PATHS = [
    BASE_GEN,
    os.path.join(BASE_GEN, "semanticpb"),
    os.path.join(BASE_GEN, "agentpb"),
]

for p in GEN_PATHS:
    if p not in sys.path:
        sys.path.insert(0, p)

import concurrent.futures
import grpc
from handlers.semantic_handler import SemanticHandler
import semantic_service_pb2_grpc as pb2_grpc
from core.chunker import FixedSizeChunker
from adapters.embedder_adapter import EmbedderAdapter

from core.ingestion_service import IngestionService
def serve():
    
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)
    server = grpc.server(executor)
    
    pb2_grpc.add_SemanticServiceServicer_to_server(SemanticHandler(), server)
    
    
    port = "50085"
    server.add_insecure_port(f"[::]:{port}")
    
    print(f"Semantic gRPC Server started on port {port}...")
    
    server.start()
    server.wait_for_termination()
    
    
    
if __name__ == "__main__":
    #serve()
    
    s_chunker = FixedSizeChunker()
    embedder = EmbedderAdapter()
    ingestion_service = IngestionService(s_chunker , embedder)
    
    with open("/run/media/avesta/sam/Project/CORT-Engine/text_for_test/text1.txt") as f:
    
        file_1 = f.read()
        print(ingestion_service._process_document(file_1))
    
    
