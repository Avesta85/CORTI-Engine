from typing import Optional , List , Dict , Any
from pydantic import BaseModel , Field , ConfigDict


# document_level metadata :


class BaseDocumentMetadata(BaseModel):
    
    schema_version: int = Field(
        default= 1,
        description= "Version identifier for backward/forward compatibility"
    )
    
    file_name: str = Field(..., description="Original name of the uploaded file")
    file_size_bytes: int = Field(..., ge=0, description="Raw file size in bytes")
    language: str = Field(default="fa", description="Primary content language code")
    author: Optional[str] = Field(default=None, description="Author, owner, or issuing organization")
    tags: List[str] = Field(default_factory=list, description="Categorization and search tags")
    custom_attributes: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Arbitrary key-value store for unexpected dynamic fields"
    )
    
    
    model_config = ConfigDict(extra="allow", populate_by_name=True)
    
    
class PDFDocumentMetadata(BaseDocumentMetadata):
    """
    Specialized metadata for PDF documents.
    """
    page_count: int = Field(..., ge=1, description="Total number of pages")
    is_scanned: bool = Field(default=False, description="Flag indicating if OCR extraction was required")
    has_tables: bool = Field(default=False, description="Flag indicating detected tabular content")
    pdf_version: Optional[str] = Field(default=None, description="PDF specification version")


class ImageDocumentMetadata(BaseDocumentMetadata):
    """
    Specialized metadata for scanned documents and standalone images.
    """
    ocr_engine: str = Field(default="PaddleOCR", description="Engine used for optical character recognition")
    image_resolution: Optional[str] = Field(default=None, description="Resolution string (e.g., 1920x1080)")
    ocr_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="Average OCR confidence score")
    
class BaseChunkMetadata(BaseModel):
    """
    Chunk-level metadata for granular retrieval and Graph alignment.
    """
    page_number: Optional[int] = Field(default=None, description="Original page number where chunk resides")
    section_title: Optional[str] = Field(default=None, description="Breadcrumb or header title containing the chunk")
    token_count: int = Field(..., ge=1, description="Calculated token length of the chunk")
    is_tabular: bool = Field(default=False, description="Whether this chunk represents parsed table cells")
    source_language: str = Field(default="fa", description="Language of this specific chunk")

    model_config = ConfigDict(extra="allow")