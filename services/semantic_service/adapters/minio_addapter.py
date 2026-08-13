import io
import os
from minio import Minio
from minio.error import S3Error



class MinIOAdapter:
    
    def __init__(self) -> None:
        self.endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")
        self.bucket_name = os.getenv("MINIO_BUCKET_NAME", "corti-storage")
        self.secure = os.getenv("MINIO_SECURE", "false").lower() == "true"
        
        
        
        self.client = Minio(
            self.endpoint,
            access_key= self.access_key,
            secret_key=self.secret_key,
            secure= self.secure
        )
        
        self._ensure_bucket_exists()
        
    def _ensure_bucket_exists(self) -> None:
        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)
            
            
    def upload_raw_file(self, object_name: str , file_bytes: bytes , contetn_type :str = "application/octet-stream") -> str:
        data_stream = io.BytesIO(file_bytes)
        size = len(file_bytes)
        
        self.client.put_object(
            bucket_name= self.bucket_name,
            object_name= object_name ,
            data = data_stream,
            length= size ,
            content_type= contetn_type
        )
        return f"{self.bucket_name}/{object_name}"
    
    
    def get_raw_file(self, object_name : str) -> bytes :
        response = self.client.get_object(self.bucket_name , object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()