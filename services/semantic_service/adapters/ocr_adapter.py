import cv2
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from pydantic import BaseModel , Field
from rapidocr_onnxruntime import RapidOCR




class OCRPrediction(BaseModel):
    """Normalized payload returned by any OCR adapter implementation."""
    raw_text: str = Field(..., description="Raw concatenated text output")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Average confidence score")
    lines: List[str] = Field(default_factory=list, description="Extracted lines in reading order")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Engine-specific details")
    
    
class BaseOCRAdapter(ABC):
    """Abstract interface that all OCR engine adapters must satisfy."""

    @abstractmethod
    def predict(self, image_bytes: bytes) -> OCRPrediction:
        """Process image bytes and return normalized OCR output."""
        pass
    
    
    
import re
import cv2
import numpy as np
from adapters.ocr_adapter import BaseOCRAdapter, OCRPrediction


class RapidOCRAdapter(BaseOCRAdapter):
    RE_RTL_CHARS = re.compile(r'[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]')
    RE_LTR_CHARS = re.compile(r'[a-zA-Z0-9]')

    def __init__(self, line_height_threshold: int = 12, **kwargs) -> None:
        from rapidocr_onnxruntime import RapidOCR
        self.engine = RapidOCR(**kwargs)
        self.line_height_threshold = line_height_threshold

    def _is_rtl_line(self, line_text: str) -> bool:
        """تشخیص جهت غالب سطر بر اساس تعداد کاراکترهای فارسی/عربی در برابر لاتین."""
        rtl_count = len(self.RE_RTL_CHARS.findall(line_text))
        ltr_count = len(self.RE_LTR_CHARS.findall(line_text))
        return rtl_count >= ltr_count

    def _cluster_and_sort_lines(self, ocr_result: list) -> list:
        """گروه‌بندی باکس‌ها در سطرهای مشترک و مرتب‌سازی افقی بر اساس زبان هر سطر."""
        if not ocr_result:
            return []

        # ۱. مرتب‌سازی اولیه بر اساس مختصات عمودی بالای باکس (y_top)
        valid_items = [r for r in ocr_result if r[1].strip()]
        valid_items.sort(key=lambda r: r[0][0][1])

        lines: list[list] = []
        current_line: list = []
        current_line_y: float | None = None

        # ۲. دسته‌بندی باکس‌ها در سطرهای مجزا
        for item in valid_items:
            box = item[0]
            y_top = box[0][1]

            if current_line_y is None or abs(y_top - current_line_y) <= self.line_height_threshold:
                current_line.append(item)
                current_line_y = y_top if current_line_y is None else (current_line_y + y_top) / 2
            else:
                lines.append(current_line)
                current_line = [item]
                current_line_y = y_top

        if current_line:
            lines.append(current_line)

        # ۳. مرتب‌سازی افقی هر سطر بر اساس جهت خط (RTL: راست‌به‌چپ | LTR: چپ‌به‌راست)
        final_sorted_items = []
        for line in lines:
            line_content = " ".join(t for _, t, _ in line)
            is_rtl = self._is_rtl_line(line_content)

            # اگر فارسی باشد: X نزولی (reverse=True)؛ اگر انگلیسی باشد: X صعودی (reverse=False)
            line.sort(key=lambda item: item[0][0][0], reverse=is_rtl)
            final_sorted_items.extend(line)

        return final_sorted_items

    def predict(self, image_bytes: bytes) -> OCRPrediction:
        if not image_bytes:
            return OCRPrediction(raw_text="", confidence=0.0, lines=[])

        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            raise ValueError("Failed to decode image bytes in OCR adapter.")

        ocr_result, elapse_list = self.engine(img)

        if not ocr_result:
            return OCRPrediction(
                raw_text="",
                confidence=0.0,
                lines=[],
                metadata={"engine": "RapidOCR", "boxes_detected": 0}
            )

        sorted_ocr_result = self._cluster_and_sort_lines(ocr_result)

        extracted_lines = []
        confidences = []

        for box, text, score in sorted_ocr_result:
            clean_line = text.strip()
            if clean_line:
                extracted_lines.append(clean_line)
                confidences.append(float(score))

        avg_conf = sum(confidences) / max(len(confidences), 1)

        return OCRPrediction(
            raw_text="\n".join(extracted_lines),
            confidence=round(avg_conf, 2),
            lines=extracted_lines,
            metadata={
                "engine": "RapidOCR-ONNX",
                "boxes_detected": len(extracted_lines),
                "elapse_ms": elapse_list
            }
        )