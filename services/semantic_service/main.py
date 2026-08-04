import concurrent.futures
import grpc

import semantic_service_pb2_grpc as pb2_grpc
from handlers.semantic_handler import SemanticHandler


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
    serve()
    