import sys
import os
from turtle import mode
from urllib import request
import grpc


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_GEN_PYTHON = os.path.abspath(os.path.join(CURRENT_DIR, "..", "..", "..", "pkg", "gen", "python"))

if ROOT_GEN_PYTHON not in sys.path:
    sys.path.append(ROOT_GEN_PYTHON)


from agentpb import agent_service_pb2 as agent_pb2
from agentpb import agent_service_pb2_grpc as agent_pb2_grpc


class AgentClient:
    
    def __init__(self, target_addr: str | None = None) -> None:
        addr = target_addr or "localhost:50086"
        
        self.channel = grpc.insecure_channel(addr)
        
        self.stub = agent_pb2_grpc.AgentServiceStub(self.channel)
        
        
    def ask(self, prompt: str , model_name: str):
        request = agent_pb2.AskRequest(
            prompt= prompt,
            model_name= model_name
        )
        
        return self.stub.Ask(request)
    
    def close(self):
        self.channel.close()
        