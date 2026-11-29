
import concurrent.futures
import grpc
from handlers.api_server_handler import SemanticHandler
import gen.python.semanticpb.semantic_service_pb2_grpc as pb2_grpc

class SemanticServiceApplication:
    
    def __init__(self):
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)
        self.server = grpc.server(self.executor)
    
        pb2_grpc.add_SemanticServiceServicer_to_server(SemanticHandler(), self.server)
    
    
        self.port = "50085"
        self.server.add_insecure_port(f"[::]:{self.port}")
        
    def start(self):
        print(f"Semantic gRPC Server started on port {self.port}...")
            
        self.server.start()
        self.server.wait_for_termination()