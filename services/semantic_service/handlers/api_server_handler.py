import grpc


from gen.python.semanticpb import semantic_service_pb2 as pb2
from gen.python.semanticpb import semantic_service_pb2_grpc as pb2_grpc

from gen.python.agentpb import agent_service_pb2 as agent_pb2
from gen.python.agentpb import agent_service_pb2_grpc as agent_pb2_grpc

from adapters.agent_client import AgentClient

from adapters.minio_adapter import MinIOAdapter
class SemanticHandler(pb2_grpc.SemanticServiceServicer):
    
    def __init__(self , agent_client: AgentClient | None = None , minio_adapter: MinIOAdapter | None = None) -> None:
        self.agent_client = agent_client or AgentClient()
        self.minio_adapter = minio_adapter or MinIOAdapter()
        
    def IngestFile(self, request:pb2.IngestFileRequest , context:grpc.ServicerContext):
        # TODO: Wire gRPC IngestFile handler to core.ingestion_service.IngestionService
        task_id = request.task_id
        permission_level = request.permission_level
        
        saved_path = self.minio_adapter.upload_raw_file(object_name= request.file.file_name , 
                                        file_bytes= request.file.content , contetn_type= request.file.mime_type)
        
        return pb2.IngestFileResponse(semantic_status_code=200 , processed_chunks=12)

    def GetContext(self, request:pb2.GetContextRequest, context:grpc.ServicerContext):
        # TODO: Wire gRPC GetContext handler to DBAdapter.search_similar_chunks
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