from pathlib import Path

from adapters.db_adapter import DBAdapter, DB_DocumentStatus
from adapters.embedder_adapter import EmbedderAdapter
from adapters.minio_adapter import MinIOAdapter
from core.chunker import ChunkerProtocol, FixedSizeChunker
from core.extractor import DocumentExtractor
from core.hash_function import sha256_hash


class IngestionService:

    def __init__(
        self,
        chunker: ChunkerProtocol,
        embedder: EmbedderAdapter,
        db_adapter: DBAdapter,
        minio_adapter: MinIOAdapter,
        extractor_adapter: DocumentExtractor,
    ) -> None:
        self.chunker = chunker
        self.embedder = embedder
        self.db = db_adapter
        self.minio = minio_adapter
        self.extractor = extractor_adapter

    def _extract_and_index(
        self,
        file_minio_path: str,
        content_hash: str,
        file_name: str,
        file_content: bytes,
        file_mime_type: str,
        file_permission: int,
    ) -> int:
        extracted_file = self.extractor.extract(
            file_bytes=file_content,
            file_name_or_ext=file_name,
            declared_mime=file_mime_type,
        )

        doc_id = self.db.upsert_document(
            file_path=file_minio_path,
            content_hash=content_hash,
            content=extracted_file.markdown_content,
            mime_type=file_mime_type,
            permission_level=file_permission,
            metadata=extracted_file.metadata,
        )

        try:
            processed_chunks = self._process_document(extracted_file.markdown_content)

            ready_chunk_list = [
                {
                    "document_id": doc_id,
                    "parent_chunk_id": None,
                    "chunk_index": chunk["chunk_num"],
                    "chunk_content": chunk["content"],
                    "chunk_vector": chunk["vector"],
                    "start_char": chunk.get("start_char"),
                    "end_char": chunk.get("end_char"),
                    "permission_level": file_permission,
                    "metadata": {},
                }
                for chunk in processed_chunks
            ]

            if ready_chunk_list:
                self.db.bulk_create_chunks(ready_chunk_list)

            self.db.update_document_status(doc_id, DB_DocumentStatus.PROCESSED)
            return len(ready_chunk_list)
        except Exception:
            self.db.update_document_status(doc_id, DB_DocumentStatus.FAILED)
            raise

    def ingestion_route(
        self,
        file_name: str,
        file_content: bytes,
        file_mime_type: str,
        file_permission: int = 0,
    ) -> int:
        content_hash = sha256_hash(file_content)
        db_doc = self.db.get_document_by_hash(content_hash)
        file_minio_path = self.minio.generate_object_path(content_hash, file_name)

        if not db_doc:
            self.minio.upload_raw_file(file_minio_path, file_content, file_mime_type)
            return self._extract_and_index(
                file_minio_path=file_minio_path,
                content_hash=content_hash,
                file_name=file_name,
                file_content=file_content,
                file_mime_type=file_mime_type,
                file_permission=file_permission,
            )

        doc_status = db_doc.status
        if doc_status in (DB_DocumentStatus.PENDING, DB_DocumentStatus.PROCESSED):
            return 0
        if doc_status == DB_DocumentStatus.FAILED:
            return self._extract_and_index(
                file_minio_path=file_minio_path,
                content_hash=content_hash,
                file_name=file_name,
                file_content=file_content,
                file_mime_type=file_mime_type,
                file_permission=file_permission,
            )

        return 0

    def _process_document(self, raw_content: str) -> list[dict]:
        if not raw_content or not raw_content.strip():
            return []

        chunks = self.chunker.split_text(raw_content)
        if not chunks:
            return []

        texts_to_embed = [c["content"] for c in chunks]
        embeddings = self.embedder.get_embedding_batch(texts_to_embed)

        return [
            {
                "chunk_num": chunk["chunk_num"],
                "content": chunk["content"],
                "vector": vector,
                "start_char": chunk.get("start_char"),
                "end_char": chunk.get("end_char"),
            }
            for chunk, vector in zip(chunks, embeddings)
        ]


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    sample_path = Path(__file__).resolve().parent.parent / "samples" / "sample.md"
    if not sample_path.exists():
        raise FileNotFoundError(f"Place a test file at {sample_path} before running standalone ingestion.")

    chunker = FixedSizeChunker()
    embedder = EmbedderAdapter()
    minio_a = MinIOAdapter()
    extractor = DocumentExtractor()
    db_a = DBAdapter()
    ingest_s = IngestionService(chunker, embedder, db_a, minio_a, extractor)

    try:
        file_bytes = sample_path.read_bytes()
        chunks_count = ingest_s.ingestion_route(sample_path.name, file_bytes, "text/markdown", 0)
        print(f"Ingested {chunks_count} chunks from {sample_path.name}.")
    finally:
        db_a.close()
