import concurrent.futures
import grpc
import os
import sys

from core.agent import Agent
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
        
import agent_service_pb2_grpc as pb2_grpc
from handlers.agent_handler import AgentHandler

if os.getenv("HTTPS_PROXY"):
    os.environ["HTTPS_PROXY"] = os.environ["HTTPS_PROXY"]


def serve():
    executor = concurrent.futures.ThreadPoolExecutor(max_workers= 1)
    
    server = grpc.server(executor)
    
    agent = Agent()
    
    pb2_grpc.add_AgentServiceServicer_to_server(AgentHandler(agent=agent),server)
    
    port = "50086"
    server.add_insecure_port(f"[::]:{port}")
    
    print(f"Agent gRPC Server started on port {port}...")
    
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()