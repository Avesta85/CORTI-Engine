import time

from agentpb import agent_service_pb2 as pb2
from agentpb import agent_service_pb2_grpc as pb2_grpc
from core.agent import Agent
import grpc


def extract_token_text(content) -> str:

    if not content:
        return ""


    if isinstance(content, str):
        return content

  
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict):
                
                if "text" in block and block["text"]:
                    text_parts.append(str(block["text"]))
                
                elif "thinking" in block and block["thinking"]:
                    text_parts.append(str(block["thinking"]))
            elif isinstance(block, str):
                text_parts.append(block)

        return "".join(text_parts)

    return str(content)

class AgentHandler(pb2_grpc.AgentServiceServicer):
    
    def __init__(self, agent: Agent) -> None:
        super().__init__()
        
        self.agent = agent
        
        
    def Ask(self, request: pb2.AskRequest, context:grpc.ServicerContext):
        
        prompt = request.prompt
        model_name = request.model_name
        
        
        
        
        
        for response_chunk in self.agent.ask_from_agent(prompt=prompt , model_name= model_name):
            raw_content = getattr(response_chunk, "content", response_chunk)
            token_text = extract_token_text(raw_content)
            
            if token_text:
                yield pb2.AskResponse(token=token_text, is_finished=False)
            
        yield pb2.AskResponse(token="\n", is_finished=True)