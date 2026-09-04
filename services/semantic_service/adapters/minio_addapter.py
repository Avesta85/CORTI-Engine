import datetime
import io
import os
from typing import Tuple
from minio import Minio
from minio.error import S3Error



class MinIOAdapter:
    
    def __init__(self) -> None:
        self.endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000").strip()
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin").strip()
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin").strip()
        self.bucket_name = os.getenv("MINIO_BUCKET_NAME", "corti-storage").strip()
        self.secure = os.getenv("MINIO_SECURE", "false").lower().strip() == "true"
        
        
        
        self.client = Minio(
            self.endpoint,
            access_key= self.access_key,
            secret_key=self.secret_key,
            secure= False
        )
        
        self._ensure_bucket_exists()
        
    def _ensure_bucket_exists(self) -> None:
        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)
            
    
    def generate_object_path(self, content_hash: str , original_filename:str)-> str:
        _, ext = os.path.splitext(original_filename)
        ext = ext.lower() if ext else ""
            
        prefix_1 = content_hash[:2]
        prefix_2 = content_hash[2:4]
    
        return f"documents/{prefix_1}/{prefix_2}/{content_hash}{ext}"
        
    def upload_raw_file(self, object_name: str , file_bytes: bytes , contetn_type :str = "application/octet-stream") -> bool:
        if not self.file_exists(object_name):
            data_stream = io.BytesIO(file_bytes)
            self.client.put_object(
                bucket_name= self.bucket_name,
                object_name= object_name ,
                data = data_stream,
                length= len(file_bytes) ,
                content_type= contetn_type
            )
            return True
        return False
    
    
    def get_raw_file(self, object_name : str) -> bytes :
        response = None
        try:
            response = self.client.get_object(self.bucket_name, object_name)
            return response.read()
        except S3Error as e:
            raise FileNotFoundError(f"object_name:{object_name} not found! : {e}")
        finally:
            if response:
                response.close()
                response.release_conn()
    
    def file_exists(self, object_name: str) -> bool:
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except S3Error:
            return False
        
    def delete_file(self, object_name: str) -> None:
        try:
            self.client.remove_object(self.bucket_name, object_name)
        except S3Error:
            pass
            
            
if __name__ == "__main__":
    
    a = MinIOAdapter()
    
    print(a.generate_object_path("dfhdjfdjkhfjjhjkhdjhajf", "sample.txt"))