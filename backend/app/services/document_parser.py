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
            "balance_sheet": ["balance sheet", "assets", "liabilities", "equity", "schedule"],
            "profit_loss": ["profit and loss", "income statement", "revenue", "expenses", "turnover"],
            "cash_flow": ["cash flow", "operating activities", "investing activities"],
            "gstr_2a": ["gstr-2a", "gstr 2a", "auto-populated", "inward supplies"],
            "gstr_3b": ["gstr-3b", "gstr 3b", "summary return", "itc claimed"],
            "gstr_1": ["gstr-1", "gstr 1", "outward supplies", "b2b invoices"],
            "gst_return": ["gst", "gstin", "gstr", "input tax credit"],
            "bank_statement": ["bank statement", "opening balance", "closing balance", "transaction",
                               "passbook", "account statement"],
            "bank_passbook": ["passbook", "savings account", "current account"],
            "audit_report": ["auditor", "audit report", "statutory audit", "caro"],
            "itr": ["income tax return", "itr", "assessment year", "computation of income"],
            "credit_rating": ["rating rationale", "credit rating", "crisil", "icra",
                              "care ratings", "india ratings", "acuite", "brickwork"],
            "sanction_letter": ["sanction letter", "sanctioned amount", "terms of sanction",
                                "facility sanctioned"],
            "cma_data": ["cma data", "projected balance sheet", "projected p&l",
                         "fund flow statement", "maximum permissible bank finance"],
            "shareholding_pattern": ["shareholding pattern", "promoter holding",
                                     "public holding", "institutional investors"],
            "board_resolution": ["board resolution", "board of directors", "resolved that",
                                 "minutes of meeting"],
            "annual_report": ["annual report", "director's report", "management discussion",
                              "corporate governance"],
            "mca_filing": ["form aoc-4", "form mgt-7", "registrar of companies"],
            "valuation_report": ["valuation report", "fair market value", "valuer",
                                 "asset valuation"],
            "cibil_report": ["cibil", "credit score", "credit information report",
                             "credit bureau"],
            "project_report": ["project report", "project cost", "means of finance",
                               "projected profitability"],
        }
        # Score each type; pick the best match
        best_type = "other"
        best_score = 0
        for doc_type, kws in keywords.items():
            matches = sum(1 for kw in kws if kw in text_lower)
            if matches > best_score:
                best_score = matches
                best_type = doc_type

        # Require at least 2 keyword matches
        return best_type if best_score >= 2 else "other"
