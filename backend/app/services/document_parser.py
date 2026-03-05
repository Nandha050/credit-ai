"""Document Parser — extracts text and structured data from PDFs."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pdfplumber

logger = logging.getLogger(__name__)


class DocumentParser:
    """Parse and extract content from uploaded documents."""

    @staticmethod
    async def extract_text_pymupdf(file_path: str) -> str:
        """Fast text extraction using PyMuPDF."""
        text_parts: list[str] = []
        try:
            doc = fitz.open(file_path)
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed for {file_path}: {e}")
            raise
        return "\n".join(text_parts)

    @staticmethod
    async def extract_tables(file_path: str) -> list[list[list[str]]]:
        """Extract tabular data using pdfplumber."""
        tables: list[list[list[str]]] = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
        except Exception as e:
            logger.error(f"Table extraction failed for {file_path}: {e}")
            raise
        return tables

    @staticmethod
    async def parse_document(file_path: str) -> dict[str, Any]:
        """Full document parsing — text + tables."""
        parser = DocumentParser()
        text = await parser.extract_text_pymupdf(file_path)
        tables = await parser.extract_tables(file_path)

        return {
            "text": text,
            "tables": tables,
            "page_count": len(fitz.open(file_path)),
            "file_name": Path(file_path).name,
        }

    @staticmethod
    def detect_document_type(text: str) -> str:
        """Heuristic detection of document type from content."""
        text_lower = text.lower()
        keywords = {
            "balance_sheet": ["balance sheet", "assets", "liabilities", "equity"],
            "profit_loss": ["profit and loss", "income statement", "revenue", "expenses"],
            "cash_flow": ["cash flow", "operating activities", "investing activities"],
            "gst_return": ["gst", "gstin", "gstr"],
            "bank_statement": ["bank statement", "opening balance", "closing balance", "transaction"],
            "audit_report": ["auditor", "audit report", "statutory audit"],
            "itr": ["income tax return", "itr", "assessment year"],
        }
        for doc_type, kws in keywords.items():
            matches = sum(1 for kw in kws if kw in text_lower)
            if matches >= 2:
                return doc_type
        return "other"
