import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


load_dotenv()




class Agent:
    
    def __init__(self) -> None:
        pass
    
    
    
    def ask_from_agent(self , prompt: str , model_name : str):
        llm = ChatGoogleGenerativeAI(model = model_name)
        
        print("sending for llm ....")
        for chunk in llm.stream(prompt):
            print(chunk.content)
            yield chunk
            
        