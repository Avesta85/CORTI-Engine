import time

import semantic_service_pb2 as pb2
import semantic_service_pb2_grpc as pb2_grpc
import grpc


class SemanticHandler(pb2_grpc.SemanticServiceServicer):
    
    def IngestFile(self, request:pb2.IngestFileRequest , context:grpc.ServicerContext):
        task_id = request.task_id
        
        
        
        return pb2.IngestFileResponse(status_code=200 , processed_chunks=12)

    def GetContext(self, request:pb2.GetContextRequest, context:grpc.ServicerContext):
        return pb2.GetContextResponse(raw_context= "mock text for testing")
    
    def ProcessQuery(self, request: pb2.ProcessQueryRequest, context:grpc.ServicerContext):
        
        dummy_tokens = ["hello" , "world"]
        
        for i in range(1000):
            time.sleep(0.05)
            yield pb2.ProcessQueryResponse(token= dummy_tokens[i % 2] , is_finished= False)
        
        yield pb2.ProcessQueryResponse(token="" , is_finished= True)