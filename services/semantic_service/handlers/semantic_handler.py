from pyexpat import model
import time
import grpc


from semanticpb import semantic_service_pb2 as pb2
from semanticpb import semantic_service_pb2_grpc as pb2_grpc

from agentpb import agent_service_pb2 as agent_pb2
from agentpb import agent_service_pb2_grpc as agent_pb2_grpc

from adapters.agent_client import AgentClient

class SemanticHandler(pb2_grpc.SemanticServiceServicer):
    
    def __init__(self , agent_client: AgentClient | None = None) -> None:
        self.agent_client = agent_client or AgentClient()
        
    def IngestFile(self, request:pb2.IngestFileRequest , context:grpc.ServicerContext):
        task_id = request.task_id
        permission_level = request.permission_level
        content = request.raw_content
        
        # service calling
        
        return pb2.IngestFileResponse(status_code=200 , processed_chunks=12)

    def GetContext(self, request:pb2.GetContextRequest, context:grpc.ServicerContext):
        
        # service calling
        
        return pb2.GetContextResponse(raw_context= "mock text for testing")
    
    def ProcessQuery(self, request: pb2.ProcessQueryRequest, context:grpc.ServicerContext):
        
        # service calling 
        
        user_query = request.user_query
        model_name = "gemma-4-31b-it"
        response_stream = self.agent_client.ask(prompt= user_query,model_name= model_name)
        
        for agent_response in response_stream:
            yield pb2.ProcessQueryResponse(
                token= agent_response.token ,
                is_finished= agent_response.is_finished
            )