"""API Routes — Document Upload & Management."""

from __future__ import annotations

import uuid
import shutil
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks

from app.config import get_settings
from app.models.schemas import DocumentUploadResponse, DocumentOut
from app.services.document_parser import DocumentParser
from app.services.ocr_processor import OCRProcessor
from app.services.financial_extractor import FinancialExtractor
from app.services.data_cleaner import DataCleaner
from app.services.gst_analyzer import GSTAnalyzer
from app.services.bank_statement_analyzer import BankStatementAnalyzer

router = APIRouter()
settings = get_settings()


async def _process_document(file_path: str, doc_id: str, company_id: str):
    """Background task: parse, OCR, and extract financial data."""
    parser = DocumentParser()
    ocr = OCRProcessor()
    extractor = FinancialExtractor()
    cleaner = DataCleaner

    try:
        # Detect if OCR is needed
        result = await ocr.process(file_path)
        text = result["text"]

        # Also extract tables
        tables = await parser.extract_tables(file_path)

        # Detect document type
        doc_type = parser.detect_document_type(text)

        # Extract financial figures
        text_data = await extractor.extract_from_text(text)
        table_data = await extractor.extract_from_tables(tables)

        # Merge and clean
        merged = {**text_data, **table_data}
        cleaned = cleaner.clean_financial_record(merged)
        cleaned = cleaner.fill_derived_fields(cleaned)

        # Compute ratios
        ratios = extractor.compute_ratios(cleaned)
        cleaned.update(ratios)

        # Run specialised analyzers based on document type
        gst_analysis = None
        banking_analysis = None

        if doc_type in ("gst_return", "gstr_2a", "gstr_3b", "gstr_1"):
            gst = GSTAnalyzer()
            gst_analysis = gst.full_analysis([text])

        if doc_type in ("bank_statement", "bank_passbook"):
            bsa = BankStatementAnalyzer()
            banking_analysis = bsa.full_analysis([text])

        # TODO: persist to database
        return {
            "doc_id": doc_id,
            "status": "parsed",
            "doc_type": doc_type,
            "parsed_data": cleaned,
            "gst_analysis": gst_analysis,
            "banking_analysis": banking_analysis,
        }

    except Exception as e:
        # TODO: update document status to 'failed' in DB
        return {"doc_id": doc_id, "status": "failed", "error": str(e)}


@router.post("/upload-documents", response_model=list[DocumentUploadResponse])
async def upload_documents(
    company_id: str = Form(...),
    files: list[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """Upload one or more documents for a company.

    **Request:** multipart/form-data with `company_id` and `files[]`.

    **Response:**
    ```json
    [
      {
        "id": "uuid",
        "file_name": "balance_sheet_2024.pdf",
        "doc_type": "balance_sheet",
        "status": "processing"
      }
    ]
    ```
    """
    upload_dir = Path(settings.UPLOAD_DIR) / company_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    results: list[DocumentUploadResponse] = []

    for file in files:
        doc_id = str(uuid.uuid4())
        file_path = upload_dir / f"{doc_id}_{file.filename}"

        # Save file to disk
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Queue background processing
        background_tasks.add_task(_process_document, str(file_path), doc_id, company_id)

        results.append(
            DocumentUploadResponse(
                id=uuid.UUID(doc_id),
                file_name=file.filename or "unknown",
                doc_type="other",
                status="processing",
            )
        )

    return results


@router.get("/documents/{company_id}", response_model=list[DocumentOut])
async def list_documents(company_id: str):
    """List all documents for a company.

    **Response:**
    ```json
    [
      {
        "id": "uuid",
        "company_id": "uuid",
        "file_name": "balance_sheet.pdf",
        "doc_type": "balance_sheet",
        "status": "parsed",
        "uploaded_at": "2025-01-01T00:00:00Z",
        "parsed_data": {}
      }
    ]
    ```
    """
    # TODO: query DB
    return []


@router.get("/documents/{company_id}/{doc_id}")
async def get_document(company_id: str, doc_id: str):
    """Get details for a specific document."""
    # TODO: query DB
    raise HTTPException(status_code=404, detail="Document not found.")
