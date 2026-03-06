"""MongoDB document helpers — enums and factory functions for each collection.

Collections:
  companies, documents, financial_records, litigation_cases,
  news_articles, risk_scores, cam_reports, due_diligence_notes,
  gst_analysis, banking_analysis, regulatory_findings
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone
from typing import Any


# ── Enums (reused across routes) ──────────────────────────

class DocumentTypeEnum(str, enum.Enum):
    balance_sheet = "balance_sheet"
    profit_loss = "profit_loss"
    cash_flow = "cash_flow"
    gst_return = "gst_return"
    gstr_2a = "gstr_2a"
    gstr_3b = "gstr_3b"
    gstr_1 = "gstr_1"
    bank_statement = "bank_statement"
    bank_passbook = "bank_passbook"
    itr = "itr"
    audit_report = "audit_report"
    credit_rating = "credit_rating"
    sanction_letter = "sanction_letter"
    cma_data = "cma_data"
    shareholding_pattern = "shareholding_pattern"
    board_resolution = "board_resolution"
    annual_report = "annual_report"
    mca_filing = "mca_filing"
    valuation_report = "valuation_report"
    cibil_report = "cibil_report"
    project_report = "project_report"
    other = "other"


class ProcessingStatusEnum(str, enum.Enum):
    uploaded = "uploaded"
    processing = "processing"
    parsed = "parsed"
    failed = "failed"


class LitigationStatusEnum(str, enum.Enum):
    active = "active"
    resolved = "resolved"
    dismissed = "dismissed"
    unknown = "unknown"


class SentimentEnum(str, enum.Enum):
    positive = "positive"
    negative = "negative"
    neutral = "neutral"


class ReportStatusEnum(str, enum.Enum):
    generating = "generating"
    ready = "ready"
    failed = "failed"


# ── Helpers ───────────────────────────────────────────────

def _new_id() -> str:
    """Generate a new string UUID for _id."""
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ── Document factories (each returns a plain dict for Mongo insert) ──

def make_company(**kw) -> dict:
    doc = {
        "_id": kw.get("_id", _new_id()),
        "name": kw["name"],
        "industry": kw.get("industry"),
        "sector": kw.get("sector"),
        "incorporation_date": kw.get("incorporation_date"),
        "registered_address": kw.get("registered_address"),
        "website": kw.get("website"),
        "promoter_names": kw.get("promoter_names", []),
        "loan_amount_requested": kw.get("loan_amount_requested"),
        "loan_purpose": kw.get("loan_purpose"),
        "metadata": kw.get("metadata", {}),
        "created_at": kw.get("created_at", _now()),
        "updated_at": kw.get("updated_at", _now()),
    }
    # Only include cin/pan when provided so sparse unique indexes work
    if kw.get("cin") is not None:
        doc["cin"] = kw["cin"]
    if kw.get("pan") is not None:
        doc["pan"] = kw["pan"]
    return doc


def make_document(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "file_name": kw["file_name"],
        "file_path": kw["file_path"],
        "file_size": kw.get("file_size"),
        "mime_type": kw.get("mime_type"),
        "doc_type": kw.get("doc_type", DocumentTypeEnum.other.value),
        "status": kw.get("status", ProcessingStatusEnum.uploaded.value),
        "extracted_text": kw.get("extracted_text"),
        "parsed_data": kw.get("parsed_data", {}),
        "error_message": kw.get("error_message"),
        "uploaded_at": kw.get("uploaded_at", _now()),
        "processed_at": kw.get("processed_at"),
    }


def make_financial_record(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "document_id": kw.get("document_id"),
        "fiscal_year": kw.get("fiscal_year", "FY2024-25"),
        "revenue": kw.get("revenue"),
        "cost_of_goods": kw.get("cost_of_goods"),
        "gross_profit": kw.get("gross_profit"),
        "operating_expenses": kw.get("operating_expenses"),
        "ebitda": kw.get("ebitda"),
        "depreciation": kw.get("depreciation"),
        "ebit": kw.get("ebit"),
        "interest_expense": kw.get("interest_expense"),
        "net_profit": kw.get("net_profit"),
        "total_assets": kw.get("total_assets"),
        "current_assets": kw.get("current_assets"),
        "fixed_assets": kw.get("fixed_assets"),
        "total_liabilities": kw.get("total_liabilities"),
        "current_liabilities": kw.get("current_liabilities"),
        "long_term_debt": kw.get("long_term_debt"),
        "equity": kw.get("equity"),
        "operating_cash_flow": kw.get("operating_cash_flow"),
        "investing_cash_flow": kw.get("investing_cash_flow"),
        "financing_cash_flow": kw.get("financing_cash_flow"),
        "current_ratio": kw.get("current_ratio"),
        "debt_equity_ratio": kw.get("debt_equity_ratio"),
        "interest_coverage": kw.get("interest_coverage"),
        "net_profit_margin": kw.get("net_profit_margin"),
        "return_on_equity": kw.get("return_on_equity"),
        "return_on_assets": kw.get("return_on_assets"),
        "anomaly_flags": kw.get("anomaly_flags", []),
        "raw_data": kw.get("raw_data", {}),
        "created_at": kw.get("created_at", _now()),
    }


def make_litigation_case(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "case_number": kw.get("case_number"),
        "court": kw.get("court"),
        "case_type": kw.get("case_type"),
        "status": kw.get("status", LitigationStatusEnum.unknown.value),
        "filing_date": kw.get("filing_date"),
        "parties": kw.get("parties"),
        "summary": kw.get("summary"),
        "risk_impact": kw.get("risk_impact", "medium"),
        "source_url": kw.get("source_url"),
        "discovered_at": kw.get("discovered_at", _now()),
    }


def make_news_article(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "title": kw["title"],
        "source": kw.get("source"),
        "url": kw.get("url"),
        "published_at": kw.get("published_at"),
        "snippet": kw.get("snippet"),
        "full_text": kw.get("full_text"),
        "sentiment": kw.get("sentiment", SentimentEnum.neutral.value),
        "sentiment_score": kw.get("sentiment_score"),
        "relevance_score": kw.get("relevance_score"),
        "topics": kw.get("topics", []),
        "discovered_at": kw.get("discovered_at", _now()),
    }


def make_risk_score(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "overall_score": kw.get("overall_score", 0),
        "risk_grade": kw.get("risk_grade"),
        "character_score": kw.get("character_score"),
        "capacity_score": kw.get("capacity_score"),
        "capital_score": kw.get("capital_score"),
        "collateral_score": kw.get("collateral_score"),
        "conditions_score": kw.get("conditions_score"),
        "recommended_amount": kw.get("recommended_amount"),
        "recommended_rate": kw.get("recommended_rate"),
        "recommended_tenure": kw.get("recommended_tenure"),
        "decision": kw.get("decision", "under_review"),
        "shap_values": kw.get("shap_values", {}),
        "feature_importance": kw.get("feature_importance", []),
        "explanation": kw.get("explanation"),
        "decision_explanation": kw.get("decision_explanation"),
        "loan_limit_methodology": kw.get("loan_limit_methodology"),
        "risk_reasons": kw.get("risk_reasons", []),
        "gst_risk_flag": kw.get("gst_risk_flag", False),
        "banking_health_score": kw.get("banking_health_score"),
        "dd_sentiment_score": kw.get("dd_sentiment_score"),
        "mca_flag_count": kw.get("mca_flag_count", 0),
        "model_version": kw.get("model_version"),
        "scored_at": kw.get("scored_at", _now()),
    }


def make_cam_report(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "risk_score_id": kw.get("risk_score_id"),
        "title": kw.get("title"),
        "status": kw.get("status", ReportStatusEnum.generating.value),
        "executive_summary": kw.get("executive_summary"),
        "company_profile": kw.get("company_profile", {}),
        "financial_analysis": kw.get("financial_analysis", {}),
        "industry_analysis": kw.get("industry_analysis", {}),
        "risk_analysis": kw.get("risk_analysis", {}),
        "recommendation": kw.get("recommendation", {}),
        "word_file_path": kw.get("word_file_path"),
        "pdf_file_path": kw.get("pdf_file_path"),
        "generated_at": kw.get("generated_at", _now()),
        "approved_by": kw.get("approved_by"),
        "approved_at": kw.get("approved_at"),
    }


def make_gst_analysis(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "gstin": kw.get("gstin"),
        "itc_claimed": kw.get("itc_claimed"),
        "itc_available": kw.get("itc_available"),
        "itc_mismatch_pct": kw.get("itc_mismatch_pct"),
        "revenue_per_gstr1": kw.get("revenue_per_gstr1"),
        "revenue_per_gstr3b": kw.get("revenue_per_gstr3b"),
        "revenue_per_books": kw.get("revenue_per_books"),
        "revenue_consistent": kw.get("revenue_consistent", True),
        "circular_trading_risk": kw.get("circular_trading_risk", False),
        "risk_flags": kw.get("risk_flags", []),
        "raw_data": kw.get("raw_data", {}),
        "analyzed_at": kw.get("analyzed_at", _now()),
    }


def make_banking_analysis(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "average_bank_balance": kw.get("average_bank_balance"),
        "cheque_return_ratio": kw.get("cheque_return_ratio"),
        "emi_obligations": kw.get("emi_obligations"),
        "large_cash_deposits": kw.get("large_cash_deposits", 0),
        "monthly_inflow_consistency": kw.get("monthly_inflow_consistency"),
        "circular_transactions_detected": kw.get("circular_transactions_detected", False),
        "banking_health_score": kw.get("banking_health_score"),
        "risk_flags": kw.get("risk_flags", []),
        "raw_data": kw.get("raw_data", {}),
        "analyzed_at": kw.get("analyzed_at", _now()),
    }


def make_regulatory_finding(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "source": kw["source"],
        "finding_type": kw.get("finding_type"),
        "description": kw.get("description"),
        "severity": kw.get("severity", "medium"),
        "raw_data": kw.get("raw_data", {}),
        "discovered_at": kw.get("discovered_at", _now()),
    }


def make_due_diligence_note(**kw) -> dict:
    return {
        "_id": kw.get("_id", _new_id()),
        "company_id": kw["company_id"],
        "cam_report_id": kw.get("cam_report_id"),
        "author": kw.get("author"),
        "category": kw.get("category", "other"),
        "content": kw["content"],
        "attachments": kw.get("attachments", []),
        "created_at": kw.get("created_at", _now()),
        "updated_at": kw.get("updated_at", _now()),
    }
