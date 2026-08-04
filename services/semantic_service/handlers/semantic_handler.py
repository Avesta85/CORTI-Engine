import sys
import os

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
GEN_DIR = os.path.abspath(os.path.join(CURRENT_DIR, "..","gen"))

if GEN_DIR not in sys.path:
    sys.path.append(GEN_DIR)
    
    
import semantic_service_pb2 as pb2
import semantic_service_pb2_grpc as pb2_grpc



class SemanticHandler(pb2.)
