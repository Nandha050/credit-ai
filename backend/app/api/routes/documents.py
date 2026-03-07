"""API Routes — Document Upload & Management (MongoDB / Motor)."""

from __future__ import annotations

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks

from app.config import get_settings
from app.models.database import get_db
from app.models.orm import (
    make_document, make_financial_record, make_gst_analysis,
    make_banking_analysis, ProcessingStatusEnum, DocumentTypeEnum,
    _new_id,
)
from app.models.schemas import DocumentUploadResponse, DocumentOut, _mongo_to_out
from app.services.document_processor import DocumentProcessor

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()


def _compute_derived_fields(cleaned: dict) -> dict:
    """Compute derived financial fields from available data."""
    # Equity from components
    if not cleaned.get("equity"):
        sc = cleaned.get("share_capital")
        rs = cleaned.get("reserves_surplus")
        if sc and rs:
            cleaned["equity"] = sc + rs

    # Total liabilities from components
    if not cleaned.get("total_liabilities"):
        cl = cleaned.get("current_liabilities") or 0
        ltd = cleaned.get("long_term_debt") or 0
        if cl or ltd:
            cleaned["total_liabilities"] = cl + ltd

    # Total assets from equity + liabilities (accounting identity)
    if not cleaned.get("total_assets"):
        eq = cleaned.get("equity") or 0
        tl = cleaned.get("total_liabilities") or 0
        if eq and tl:
            cleaned["total_assets"] = eq + tl

    # EBITDA from EBIT + depreciation
    if not cleaned.get("ebitda"):
        ebit = cleaned.get("ebit")
        dep = cleaned.get("depreciation")
        if ebit and dep:
            cleaned["ebitda"] = ebit + dep

    # EBIT from EBITDA - depreciation
    if not cleaned.get("ebit"):
        ebitda = cleaned.get("ebitda")
        dep = cleaned.get("depreciation")
        if ebitda and dep:
            cleaned["ebit"] = ebitda - dep

    # Gross profit
    if not cleaned.get("gross_profit"):
        rev = cleaned.get("revenue")
        cogs = cleaned.get("cost_of_goods")
        if rev and cogs:
            cleaned["gross_profit"] = rev - cogs

    # Net profit margin
    if not cleaned.get("net_profit_margin"):
        np = cleaned.get("net_profit")
        rev = cleaned.get("revenue")
        if np and rev and rev > 0:
            cleaned["net_profit_margin"] = round(np / rev, 4)

    # Interest coverage
    if not cleaned.get("interest_coverage"):
        ebit = cleaned.get("ebit") or cleaned.get("ebitda")
        ie = cleaned.get("interest_expense")
        if ebit and ie and ie > 0:
            cleaned["interest_coverage"] = round(ebit / ie, 2)

    # Debt equity ratio
    if not cleaned.get("debt_equity_ratio"):
        debt = cleaned.get("long_term_debt") or cleaned.get("total_liabilities")
        eq = cleaned.get("equity")
        if debt and eq and eq > 0:
            cleaned["debt_equity_ratio"] = round(debt / eq, 2)

    # Current ratio
    if not cleaned.get("current_ratio"):
        ca = cleaned.get("current_assets")
        cl = cleaned.get("current_liabilities")
        if ca and cl and cl > 0:
            cleaned["current_ratio"] = round(ca / cl, 2)

    # ROE
    if not cleaned.get("return_on_equity"):
        np = cleaned.get("net_profit")
        eq = cleaned.get("equity")
        if np and eq and eq > 0:
            cleaned["return_on_equity"] = round(np / eq, 4)

    # ROA
    if not cleaned.get("return_on_assets"):
        np = cleaned.get("net_profit")
        ta = cleaned.get("total_assets")
        if np and ta and ta > 0:
            cleaned["return_on_assets"] = round(np / ta, 4)

    return cleaned


async def _process_document(file_path: str, doc_id: str, company_id: str):
    """Background task: Docling OCR/parse → LLM extraction → persist to DB."""
    processor = DocumentProcessor()
    db = get_db()

    try:
        # Mark as processing
        await db.documents.update_one(
            {"_id": doc_id},
            {"$set": {"status": ProcessingStatusEnum.processing.value}},
        )
        logger.info("[Doc %s] Starting processing: %s", doc_id[:8], file_path)

        # Full pipeline: Docling + LLM
        result = await processor.full_process(file_path)

        text = result["text"]
        cleaned = result.get("financials", {})
        doc_type = result.get("doc_type", "other")
        gst_analysis = result.get("gst_analysis")
        banking_analysis = result.get("banking_analysis")

        logger.info(
            "[Doc %s] Extraction complete — doc_type=%s, text=%d chars, financials=%d fields",
            doc_id[:8], doc_type, len(text or ""),
            len([k for k, v in cleaned.items() if v is not None]) if cleaned else 0,
        )

        # Compute derived fields (equity, ratios, etc.)
        if cleaned:
            cleaned = _compute_derived_fields(cleaned)

        # Also compute ratios via FinancialExtractor if not already present
        if cleaned and not cleaned.get("current_ratio"):
            try:
                from app.services.financial_extractor import FinancialExtractor
                ratios = FinancialExtractor.compute_ratios(cleaned)
                cleaned.update(ratios)
            except Exception as e:
                logger.warning("[Doc %s] Ratio computation failed: %s", doc_id[:8], e)

        # Map string doc_type to enum value safely
        try:
            doc_type_val = DocumentTypeEnum(doc_type).value
        except ValueError:
            doc_type_val = DocumentTypeEnum.other.value

        # Update document record
        await db.documents.update_one(
            {"_id": doc_id},
            {"$set": {
                "status": ProcessingStatusEnum.parsed.value,
                "extracted_text": (text[:50000] if text else None),
                "parsed_data": {
                    "financials": cleaned,
                    "gst_analysis": gst_analysis,
                    "banking_analysis": banking_analysis,
                },
                "doc_type": doc_type_val,
                "processed_at": datetime.now(timezone.utc),
            }},
        )
        logger.info("[Doc %s] Document record updated with parsed_data", doc_id[:8])

        # ── Create FinancialRecord from extracted data ──
        key_fields = ("revenue", "total_assets", "net_profit", "ebitda", "gross_profit")
        if cleaned and any(cleaned.get(k) for k in key_fields):
            fin_doc = make_financial_record(
                company_id=company_id,
                document_id=doc_id,
                fiscal_year=cleaned.get("fiscal_year", "FY2024-25"),
                revenue=cleaned.get("revenue"),
                cost_of_goods=cleaned.get("cost_of_goods"),
                gross_profit=cleaned.get("gross_profit"),
                operating_expenses=cleaned.get("operating_expenses"),
                ebitda=cleaned.get("ebitda"),
                depreciation=cleaned.get("depreciation"),
                ebit=cleaned.get("ebit"),
                interest_expense=cleaned.get("interest_expense"),
                net_profit=cleaned.get("net_profit"),
                total_assets=cleaned.get("total_assets"),
                current_assets=cleaned.get("current_assets"),
                fixed_assets=cleaned.get("fixed_assets"),
                total_liabilities=cleaned.get("total_liabilities"),
                current_liabilities=cleaned.get("current_liabilities"),
                long_term_debt=cleaned.get("long_term_debt"),
                equity=cleaned.get("equity"),
                operating_cash_flow=cleaned.get("operating_cash_flow"),
                investing_cash_flow=cleaned.get("investing_cash_flow"),
                financing_cash_flow=cleaned.get("financing_cash_flow"),
                current_ratio=cleaned.get("current_ratio"),
                debt_equity_ratio=cleaned.get("debt_equity_ratio"),
                interest_coverage=cleaned.get("interest_coverage"),
                net_profit_margin=cleaned.get("net_profit_margin"),
                return_on_equity=cleaned.get("return_on_equity"),
                return_on_assets=cleaned.get("return_on_assets"),
                raw_data=cleaned,
            )
            await db.financial_records.insert_one(fin_doc)
            logger.info(
                "[Doc %s] FinancialRecord created — revenue=%s, net_profit=%s, equity=%s",
                doc_id[:8], cleaned.get("revenue"), cleaned.get("net_profit"), cleaned.get("equity"),
            )
        else:
            logger.warning(
                "[Doc %s] No key financial fields found — skipping FinancialRecord creation",
                doc_id[:8],
            )

        # ── Store GST analysis (only if meaningful data) ──
        if gst_analysis and isinstance(gst_analysis, dict):
            gst_doc = make_gst_analysis(
                company_id=company_id,
                itc_mismatch_pct=gst_analysis.get("itc_mismatch_pct"),
                revenue_consistent=gst_analysis.get("revenue_consistent", True),
                circular_trading_risk=gst_analysis.get("circular_trading_risk", False),
                risk_flags=gst_analysis.get("risk_flags", []),
                raw_data=gst_analysis,
            )
            await db.gst_analysis.insert_one(gst_doc)
            logger.info("[Doc %s] GST analysis record created", doc_id[:8])

        # ── Store banking analysis ──
        if banking_analysis and isinstance(banking_analysis, dict):
            bank_doc = make_banking_analysis(
                company_id=company_id,
                average_bank_balance=banking_analysis.get("average_bank_balance"),
                cheque_return_ratio=banking_analysis.get("cheque_return_ratio"),
                emi_obligations=banking_analysis.get("emi_obligations"),
                circular_transactions_detected=banking_analysis.get("circular_transactions_detected", False),
                banking_health_score=banking_analysis.get("banking_health_score"),
                risk_flags=banking_analysis.get("risk_flags", []),
                raw_data=banking_analysis,
            )
            await db.banking_analysis.insert_one(bank_doc)
            logger.info("[Doc %s] Banking analysis record created", doc_id[:8])

        logger.info("[Doc %s] Processing complete", doc_id[:8])

    except Exception as e:
        import traceback
        logger.error("[Doc %s] Processing FAILED: %s\n%s", doc_id[:8], e, traceback.format_exc())
        await db.documents.update_one(
            {"_id": doc_id},
            {"$set": {
                "status": ProcessingStatusEnum.failed.value,
                "error_message": str(e)[:1000],
            }},
        )


@router.post("/upload-documents", response_model=list[DocumentUploadResponse])
async def upload_documents(
    company_id: str = Form(...),
    files: list[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """Upload one or more documents for a company."""
    db = get_db()
    upload_dir = Path(settings.UPLOAD_DIR) / company_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    results: list[DocumentUploadResponse] = []

    for file in files:
        doc_id = _new_id()
        file_path = upload_dir / f"{doc_id}_{file.filename}"

        # Save file to disk
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Create document record in Mongo
        doc = make_document(
            _id=doc_id,
            company_id=company_id,
            file_name=file.filename or "unknown",
            file_path=str(file_path),
            file_size=file.size,
            mime_type=file.content_type,
            doc_type=DocumentTypeEnum.other.value,
            status=ProcessingStatusEnum.uploaded.value,
        )
        await db.documents.insert_one(doc)

        # Queue background processing
        background_tasks.add_task(_process_document, str(file_path), doc_id, company_id)

        results.append(
            DocumentUploadResponse(
                id=doc_id,
                file_name=file.filename or "unknown",
                doc_type="other",
                status="processing",
            )
        )

    return results


@router.get("/documents/{company_id}", response_model=list[DocumentOut])
async def list_documents(company_id: str):
    """List all documents for a company."""
    db = get_db()
    cursor = db.documents.find({"company_id": company_id}).sort("uploaded_at", -1)
    docs = await cursor.to_list(length=500)
    return [DocumentOut(**_mongo_to_out(d)) for d in docs]


@router.get("/documents/{company_id}/{doc_id}")
async def get_document(company_id: str, doc_id: str):
    """Get details for a specific document."""
    db = get_db()
    doc = await db.documents.find_one({"_id": doc_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _mongo_to_out(doc)


@router.get("/documents-status/{company_id}")
async def get_documents_status(company_id: str):
    """Check processing status of all documents for a company."""
    db = get_db()
    docs = await db.documents.find({"company_id": company_id}).to_list(length=500)
    if not docs:
        return {"status": "no_documents", "total": 0, "parsed": 0, "processing": 0, "failed": 0}

    total = len(docs)
    parsed = sum(1 for d in docs if d.get("status") == ProcessingStatusEnum.parsed.value)
    processing = sum(
        1 for d in docs
        if d.get("status") in (ProcessingStatusEnum.uploaded.value, ProcessingStatusEnum.processing.value)
    )
    failed = sum(1 for d in docs if d.get("status") == ProcessingStatusEnum.failed.value)

    if processing > 0:
        overall = "processing"
    elif failed == total:
        overall = "failed"
    else:
        overall = "parsed"

    # Collect extracted financials from all parsed documents
    all_financials: dict = {}
    for d in docs:
        pd = d.get("parsed_data")
        if pd and isinstance(pd, dict):
            fin = pd.get("financials", {})
            if fin:
                for k, v in fin.items():
                    if v is not None:
                        all_financials[k] = v

    return {
        "status": overall,
        "total": total,
        "parsed": parsed,
        "processing": processing,
        "failed": failed,
        "extracted_financials": all_financials,
    }
