"""OCR Processor — handles scanned documents using Tesseract."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

# Tesseract import with graceful fallback
try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("Tesseract / Pillow not installed — OCR disabled.")


class OCRProcessor:
    """Process scanned PDFs and images via Tesseract OCR."""

    def __init__(self, lang: str = "eng", dpi: int = 300):
        self.lang = lang
        self.dpi = dpi

    async def is_scanned_pdf(self, file_path: str) -> bool:
        """Heuristic: if PyMuPDF extracts very little text, assume scanned."""
        doc = fitz.open(file_path)
        text_len = sum(len(page.get_text()) for page in doc)
        doc.close()
        return text_len < 100  # threshold

    async def ocr_pdf(self, file_path: str) -> str:
        """Convert PDF pages to images and run OCR."""
        if not TESSERACT_AVAILABLE:
            raise RuntimeError("Tesseract is not installed. Install pytesseract and Pillow.")

        doc = fitz.open(file_path)
        text_parts: list[str] = []

        for page_num, page in enumerate(doc):
            pix = page.get_pixmap(dpi=self.dpi)
            img_path = Path(file_path).parent / f"_ocr_page_{page_num}.png"
            pix.save(str(img_path))

            img = Image.open(str(img_path))
            page_text = pytesseract.image_to_string(img, lang=self.lang)
            text_parts.append(page_text)

            # Cleanup temp image
            img_path.unlink(missing_ok=True)

        doc.close()
        return "\n".join(text_parts)

    async def ocr_image(self, image_path: str) -> str:
        """Run OCR on a single image."""
        if not TESSERACT_AVAILABLE:
            raise RuntimeError("Tesseract is not installed.")

        img = Image.open(image_path)
        return pytesseract.image_to_string(img, lang=self.lang)

    async def process(self, file_path: str) -> dict[str, Any]:
        """Main entry — detect if OCR is needed and extract text."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            needs_ocr = await self.is_scanned_pdf(file_path)
            if needs_ocr:
                logger.info(f"Scanned PDF detected — running OCR on {path.name}")
                text = await self.ocr_pdf(file_path)
                return {"text": text, "method": "ocr", "file_name": path.name}
            else:
                doc = fitz.open(file_path)
                text = "\n".join(page.get_text() for page in doc)
                doc.close()
                return {"text": text, "method": "digital", "file_name": path.name}

        elif suffix in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
            text = await self.ocr_image(file_path)
            return {"text": text, "method": "ocr", "file_name": path.name}

        else:
            raise ValueError(f"Unsupported file type: {suffix}")
