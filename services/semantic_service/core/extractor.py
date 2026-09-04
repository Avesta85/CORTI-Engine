import io
from pathlib import Path
import re
from abc import ABC, abstractmethod
from typing import Dict , Any , Optional
import magic
from markitdown import MarkItDown
from pydantic import BaseModel , Field
import unicodedata
import rapidocr_onnxruntime
import html
from charset_normalizer import from_bytes

from adapters.ocr_adapter import BaseOCRAdapter , RapidOCRAdapter
import pymupdf
import pymupdf4llm


class ExtractionResult(BaseModel):
    """Encapsulates the normalized Markdown payload and metadata."""
    markdown_content: str = Field(..., description="Cleaned, normalized Markdown text")
    char_count: int = Field(..., ge=0, description="Total length in characters")
    is_scanned: bool = Field(default=False, description="Flag indicating if OCR was utilized")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Extraction confidence score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Format-specific metadata")
    
    
class TextSanitizer:
    RE_CONTROL_CHARS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200e\u200f\u202a-\u202e]')
    RE_CID_ARTIFACTS = re.compile(r'\(cid:\d+\)')
    RE_TATWEEL = re.compile(r'\u0640')
    RE_HYPHENATED_LINEBREAK = re.compile(r'(\b[\wآ-ی]+)-\n\s*([\wآ-ی]+\b)')
    RE_BULLETS = re.compile(r'^[ \t]*[•●▪■◆★*–—]\s*', re.MULTILINE)
    RE_MULTIPLE_SPACES = re.compile(r'[^\S\r\n]+')
    RE_MULTIPLE_NEWLINES = re.compile(r'\n{3,}')
    RE_ZWNJ = re.compile(r'\u200c{2,}')
    RE_ZWNJ_EXTRA = re.compile(r'(\s+\u200c|\u200c\s+)')

    PERSIAN_CHAR_MAP = str.maketrans({
        'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'ة': 'ه', 'ۀ': 'ه',
        '٠': '0', '١': '1', '٢': '2', '٣': '3', '٤': '4',
        '٥': '5', '٦': '6', '٧': '7', '٨': '8', '٩': '9',
        '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4',
        '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9',
    })

    @classmethod
    def clean(cls, text: str, standardize_digits: bool = True) -> str:
        if not text or not isinstance(text, str):
            return ""

        text = html.unescape(text)
        text = unicodedata.normalize('NFKC', text)
        text = cls.RE_CID_ARTIFACTS.sub('', text)
        text = cls.RE_CONTROL_CHARS.sub('', text)
        text = cls.RE_TATWEEL.sub('', text)
        text = cls.RE_HYPHENATED_LINEBREAK.sub(r'\1\2', text)

        if standardize_digits:
            text = text.translate(cls.PERSIAN_CHAR_MAP)
        else:
            text = text.replace('ي', 'ی').replace('ى', 'ی').replace('ك', 'ک').replace('ة', 'ه').replace('ۀ', 'ه')

        text = cls.RE_ZWNJ.sub('\u200c', text)
        text = cls.RE_ZWNJ_EXTRA.sub(' ', text)
        text = cls.RE_BULLETS.sub('- ', text)
        text = cls.RE_MULTIPLE_SPACES.sub(' ', text)
        text = cls.RE_MULTIPLE_NEWLINES.sub('\n\n', text)

        return text.strip()
    
    
class BaseExtractorHandler(ABC):
    """Abstract interface for all format-specific extractors."""

    @abstractmethod
    def extract(self, file_bytes: bytes, file_ext: str |None = None) -> ExtractionResult:
        """Parse raw memory bytes and return structured ExtractionResult."""
        pass
    
    
    
    
# handlers :

class PlainTextHandler(BaseExtractorHandler):
    """Extracts raw text/markdown with fast-path UTF-8 and smart charset-normalizer fallback."""

    SAMPLE_SIZE: int = 32768  

    def extract(self, file_bytes: bytes, file_ext: str | None = None) -> ExtractionResult:
        if not file_bytes:
            return ExtractionResult(
                markdown_content="",
                char_count=0,
                is_scanned=False,
                quality_score=1.0,
                metadata={"encoding": "empty", "quality_status": "reliable"}
            )

        content = None
        used_encoding = "utf-8"
        quality_score = 1.0

  
        for enc in ("utf-8-sig", "utf-8"):
            try:
                content = file_bytes.decode(enc)
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue

       
        if content is None:
            sample_bytes = file_bytes[:self.SAMPLE_SIZE]
            detection_results = from_bytes(sample_bytes)
            best_guess = detection_results.best()

            if best_guess is not None:
                used_encoding = best_guess.encoding
                try:
                    content = file_bytes.decode(used_encoding)
                
                    quality_score = round(1.0 - (best_guess.percent_chaos / 100.0), 2)
                except (UnicodeDecodeError, LookupError):
                    content = None

      
        if content is None:
            used_encoding = "utf-8-replace"
            decoded_with_replacements = file_bytes.decode("utf-8", errors="replace")
            total_chars = len(decoded_with_replacements)
            replacement_count = decoded_with_replacements.count('\ufffd')

            quality_score = max(0.0, round(1.0 - (replacement_count / max(total_chars, 1)), 2))
            content = decoded_with_replacements.replace('\ufffd', '')

        cleaned_md = TextSanitizer.clean(content)

        return ExtractionResult(
            markdown_content=cleaned_md,
            char_count=len(cleaned_md),
            is_scanned=False,
            quality_score=quality_score,
            metadata={
                "detected_encoding": used_encoding,
                "quality_status": "reliable" if quality_score > 0.80 else "degraded"
            }
        )


class ImageOCRHandler(BaseExtractorHandler):
    """Placeholder for OCR on image payloads."""

    def __init__(self, ocr_adapter: BaseOCRAdapter | None = None)-> None:
        self.ocr_adapter = ocr_adapter or RapidOCRAdapter()
        
    def extract(self, file_bytes: bytes, file_ext: Optional[str] = None) -> ExtractionResult:
        prediction = self.ocr_adapter.predict(file_bytes)
        cleaned_md = TextSanitizer.clean(prediction.raw_text)

        return ExtractionResult(
            markdown_content=cleaned_md,
            char_count=len(cleaned_md),
            is_scanned=True,
            quality_score= prediction.confidence,
            metadata={"fromat": "image_ocr", **prediction.metadata}
        )
        
        

class PDFToMarkdownHandler(BaseExtractorHandler):
    """Extracts layout-aware Markdown from PDFs with rasterized fallback for scans."""
    
    MIN_IMG_DIMENSION: int = 100
    MIN_IMG_AREA_RATIO: float = 0.70
    SPARSE_TEXT_LIMIT:int = 50
    
    def __init__(self, ocr_fallback: BaseExtractorHandler |None = None, dpi: int = 200)-> None:
        self.ocr_fallback = ocr_fallback
        self.dpi = dpi
        
    def _is_full_page_scan(self, page: pymupdf.Page , native_text_len: int)->bool:
        page_area = page.rect.width * page.rect.height
        if page_area <= 0:
            return False
        
        for img_info in page.get_image_info():
            bbox = img_info.get("bbox")
            if bbox:
                img_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                
                if (img_area / page_area) >= self.MIN_IMG_AREA_RATIO and native_text_len < self.SPARSE_TEXT_LIMIT:
                    return True
        return False
        
        
        
        
    def _ocr_embedded_images(self, doc: pymupdf.Document , page: pymupdf.Page)->list[str]:
        if not self.ocr_fallback:
            return []
        
        ocr_injections = []
        
        image_list = page.get_images(full = True)
        
        for img_idx, img_meta in enumerate(image_list):
            xref = img_meta[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image.get("image")
            width = base_image.get("width", 0)
            height = base_image.get("height", 0)
            
            
            if min(height , width) < self.MIN_IMG_DIMENSION:
                continue
            
            try:
                res = self.ocr_fallback.extract(image_bytes)
                if res.markdown_content and res.quality_score > 0.4:
                    
                    ocr_injections.append(
                        f"**[Extracted content from image or table number {img_idx +1}]**\n"
                        f"{res.markdown_content.replace(chr(10), chr(10) + '>')}"
                    )
            except Exception:
                continue
            
            
        return ocr_injections
        
    
    def _rasterize_and_ocr(self, page: pymupdf.Page)-> tuple[str, float]:
        """Renders a PDF page to image bytes and runs OCR fallback."""
        
        if not self.ocr_fallback:
            return "",0.0
        
        pix = page.get_pixmap(dpi= self.dpi)
        img_bytes = pix.tobytes("png")
        ocr_result = self.ocr_fallback.extract(img_bytes)
        
        return ocr_result.markdown_content , ocr_result.quality_score
    
    
    def extract(self, file_bytes: bytes, file_ext: str | None = None) -> ExtractionResult:
        doc = None
        pages_content:list[str] = []
        page_quality_scores: list[float] = []
        scanned_pages :list[int] =[]
        
        try:
            doc = pymupdf.open(stream= file_bytes, filetype="pdf")
            total_pages = len(doc) 
            
            for page_idx in range(total_pages):
                page = doc[page_idx]
                native_text = page.get_text("text").strip()
                native_text_len = len(native_text)
                
                
                if self._is_full_page_scan(page, native_text_len) or native_text_len ==0:
                    ocr_text , ocr_quality = self._rasterize_and_ocr(page)
                    if ocr_text:
                        pages_content.append(f"<!-- Page {page_idx + 1} (Full Scan) -->\n\n{ocr_text}")
                        scanned_pages.append(page_idx + 1)
                        page_quality_scores.append(ocr_quality)
                    continue
                
                page_md = pymupdf4llm.to_markdown(doc,pages = [page_idx])
                if isinstance(page_md, list):
                    page_md = "\n\n".join(
                        c.get("text", "") if isinstance(c, dict) else str(c) for c in page_md
                    )
                    
                embedded_ocr_blocks = self._ocr_embedded_images(doc,page)
                
                combined_page_content = page_md.strip()
                if embedded_ocr_blocks:
                    combined_page_content += "\n\n" + "\n\n".join(embedded_ocr_blocks)
                    
                pages_content.append(f"<!-- Page {page_idx + 1} -->\n\n{combined_page_content}")
                page_quality_scores.append(1.0)
                
        finally:
            if doc is not None:
                doc.close()
                
                
        raw_combined = "\n\n---\n\n".join(pages_content)
        cleaned_md = TextSanitizer.clean(raw_combined)

        avg_quality = sum(page_quality_scores) / max(len(page_quality_scores), 1) if page_quality_scores else 0.0

        return ExtractionResult(
            markdown_content=cleaned_md,
            char_count=len(cleaned_md),
            is_scanned=len(scanned_pages) > 0,
            quality_score=round(avg_quality, 2),
            metadata={
                "engine": "pymupdf4llm + hybrid_embedded_ocr",
                "total_pages": total_pages,
                "fully_scanned_pages": scanned_pages,
                "extraction_mode": "hybrid_aware"
            }
        )
                
                
                
class OfficeToMarkdownHandler(BaseExtractorHandler):
    """Converts DOCX, PPTX, XLSX, and CSV to clean Markdown using MarkItDown."""
    
    
    def __init__(self)->None:
        self.engine = MarkItDown()
        
    def extract(self, file_bytes: bytes, file_ext: str | None = None) -> ExtractionResult:
        stream = io.BytesIO(file_bytes)
        
        conversion_output = self.engine.convert_stream( stream , file_extension= file_ext if file_ext else ".docx")
        
        cleaned_md = TextSanitizer.clean(conversion_output.text_content)
        
        return ExtractionResult(
            markdown_content=cleaned_md,
            char_count=len(cleaned_md),
            is_scanned=False,
            quality_score=1 ,
            metadata={"engine": "markitdown", "format": file_ext or "office"}
        )
        
        
class DocumentExtractor:
    """Robust extractor routing files based on both Magic Bytes and File Extensions."""
    
    OFFICE_EXTENSIONS = {
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".csv": "text/csv",
    }
    
    def __init__(self) -> None:
            self.ocr_handler = ImageOCRHandler()
            self.plain_text_handler = PlainTextHandler()
            self.pdf_handler = PDFToMarkdownHandler(ocr_fallback=self.ocr_handler)
            self.office_handler = OfficeToMarkdownHandler()

            self._handlers= {
                "text/plain": self.plain_text_handler,
                "text/markdown": self.plain_text_handler,
                "text/csv": self.office_handler,
                "application/json": self.plain_text_handler,
                "application/pdf": self.pdf_handler,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": self.office_handler,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": self.office_handler,
                "application/vnd.openxmlformats-officedocument.presentationml.presentation": self.office_handler,
                "image/png": self.ocr_handler,
                "image/jpeg": self.ocr_handler,
                "image/tiff": self.ocr_handler,
                "image/webp": self.ocr_handler,
            }
            
            
    def _inspect_mime(self, file_bytes: bytes ,file_ext: str | None, fallback_mime: str)->str:
        if file_ext and file_ext.lower() in self.OFFICE_EXTENSIONS :
            return self.OFFICE_EXTENSIONS[file_ext.lower()]
        
        try:
            detected = magic.from_buffer(file_bytes[:4096], mime= True)
            return detected if detected else fallback_mime
        except Exception:
            return fallback_mime
        
        
        
    def extract(
        self, 
        file_bytes: bytes, 
        file_name_or_ext: Optional[str] = None, 
        declared_mime: str = "application/octet-stream"
    ) -> ExtractionResult:
        
        if not file_bytes:
            raise ValueError("Input binary payload cannot be empty.")

        ext = None
        if file_name_or_ext:
            ext = ("." + file_name_or_ext.split(".")[-1]).lower() if "." in file_name_or_ext else file_name_or_ext.lower()

        actual_mime = self._inspect_mime(file_bytes, ext, declared_mime)
        handler = self._handlers.get(actual_mime)

        if not handler:
            if actual_mime.startswith("text/") or actual_mime == "application/xml":
                handler = self.plain_text_handler
            elif actual_mime.startswith("image/"):
                handler = self.ocr_handler
            elif actual_mime in ("application/zip", "application/x-zip-compressed") and ext in self.OFFICE_EXTENSIONS:
                handler = self.office_handler
            else:
                raise ValueError(f"Unsupported MIME type for extraction: {actual_mime} (Ext: {ext})")

        return handler.extract(file_bytes, file_ext=ext)
    
    
import sys , time , os

def run_dynamic_extraction(samples_dir: str = "samples", output_dir: str = "extraction_results") -> None:
    """
    Dynamically scans samples_dir, extracts content for every discovered file,
    and dumps Markdown outputs into output_dir.
    """
    samples_path = Path(samples_dir)
    output_path = Path(output_dir)

    if not samples_path.exists() or not samples_path.is_dir():
        print(f"[-] Directory '{samples_path.resolve()}' does not exist. Creating directory...")
        samples_path.mkdir(parents=True, exist_ok=True)
        print(f"[!] Place your test files inside '{samples_path.resolve()}' and rerun.")
        return

    # Filter out subdirectories and hidden files (e.g. .DS_Store, .gitkeep)
    discovered_files = sorted([f for f in samples_path.iterdir() if f.is_file() and not f.name.startswith(".")])

    if not discovered_files:
        print(f"[!] No files found inside '{samples_path.resolve()}'. Please add files to process.")
        return

    output_path.mkdir(parents=True, exist_ok=True)
    extractor = DocumentExtractor()

    print("=" * 80)
    print(f"[*] DocumentExtractor initialized. Processing {len(discovered_files)} discovered file(s)...")
    print("=" * 80)

    for idx, file_path in enumerate(discovered_files, start=1):
        print(f"\n[{idx}/{len(discovered_files)}] Processing: {file_path.name}")
        try:
            start_time = time.perf_counter()
            file_bytes = file_path.read_bytes()
            file_size_kb = len(file_bytes) / 1024

            result: ExtractionResult = extractor.extract(
                file_bytes=file_bytes,
                file_name_or_ext=file_path.name
            )
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            print(f"    [+] Status: Success ({elapsed_ms:.2f} ms)")
            print(f"    [+] Size: {file_size_kb:.2f} KB")
            print(f"    [+] Characters: {result.char_count}")
            print(f"    [+] Quality Score: {result.quality_score:.2f}")
            print(f"    [+] OCR Triggered: {result.is_scanned}")
            print(f"    [+] Metadata: {result.metadata}")

            output_file = output_path / f"{file_path.stem}_extracted.md"
            output_file.write_text(result.markdown_content, encoding="utf-8")
            print(f"    [+] Saved Markdown to: {output_file.name}")

        except Exception as exc:
            print(f"    [-] Extraction Failed: {type(exc).__name__} -> {exc}")

    print("\n" + "=" * 80)
    print(f"[*] Batch run completed. Results stored under: '{output_path.resolve()}'")
    print("=" * 80)


if __name__ == "__main__":
    run_dynamic_extraction(samples_dir="samples", output_dir="extraction_results")