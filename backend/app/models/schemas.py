"""Pydantic schemas for request / response validation.

MongoDB uses string _id fields, so all id fields are str.
"""

from __future__ import annotations

from datetime import datetime, date
from typing import Optional, Any

from pydantic import BaseModel, Field


# ── Helpers ──────────────────────────────────────────────
def _mongo_to_out(doc: dict) -> dict:
    """Normalise a Mongo document for Pydantic: _id → id."""
    if doc is None:
        return {}
    out = dict(doc)
    if "_id" in out:
        out["id"] = str(out.pop("_id"))
    return out


# ── Company ───────────────────────────────────────────────
class CompanyCreate(BaseModel):
    name: str
    cin: Optional[str] = None
    pan: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None
    incorporation_date: Optional[date] = None
    registered_address: Optional[str] = None
    website: Optional[str] = None
    promoter_names: list[str] = []
    loan_amount_requested: Optional[float] = None
    loan_purpose: Optional[str] = None


class CompanyOut(CompanyCreate):
    id: str
    created_at: datetime


# ── Document ─────────────────────────────────────────────
class DocumentUploadResponse(BaseModel):
    id: str
    file_name: str
    doc_type: str
    status: str


class DocumentOut(BaseModel):
    id: str
    company_id: str
    file_name: str
    doc_type: str
    status: str
    uploaded_at: datetime
    parsed_data: dict = {}


# ── Financial Record ─────────────────────────────────────
class FinancialRecordOut(BaseModel):
    id: str
    company_id: str
    fiscal_year: Optional[str] = "N/A"
    revenue: Optional[float] = None
    ebitda: Optional[float] = None
    net_profit: Optional[float] = None
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    equity: Optional[float] = None
    current_ratio: Optional[float] = None
    debt_equity_ratio: Optional[float] = None
    interest_coverage: Optional[float] = None
    net_profit_margin: Optional[float] = None
    return_on_equity: Optional[float] = None
    return_on_assets: Optional[float] = None
    anomaly_flags: list = []


# ── Risk Score ────────────────────────────────────────────
class RiskScoreOut(BaseModel):
    id: str
    company_id: str
    overall_score: float
    risk_grade: Optional[str] = None
    character_score: Optional[float] = None
    capacity_score: Optional[float] = None
    capital_score: Optional[float] = None
    collateral_score: Optional[float] = None
    conditions_score: Optional[float] = None
    recommended_amount: Optional[float] = None
    recommended_rate: Optional[float] = None
    recommended_tenure: Optional[int] = None
    decision: str = "under_review"
    shap_values: dict = {}
    feature_importance: list = []
    explanation: Optional[str] = None
    decision_explanation: Optional[str] = None
    loan_limit_methodology: Optional[str] = None
    risk_reasons: list = []
    gst_risk_flag: bool = False
    banking_health_score: Optional[float] = None
    dd_sentiment_score: Optional[float] = None
    mca_flag_count: int = 0
    scored_at: datetime


# ── Litigation ────────────────────────────────────────────
class LitigationOut(BaseModel):
    id: str
    company_id: str
    case_number: Optional[str] = None
    court: Optional[str] = None
    case_type: Optional[str] = None
    status: str = "unknown"
    summary: Optional[str] = None
    risk_impact: str = "medium"
    source_url: Optional[str] = None


# ── News ──────────────────────────────────────────────────
class NewsArticleOut(BaseModel):
    id: str
    company_id: str
    title: str
    source: Optional[str] = None
    url: Optional[str] = None
    published_at: Optional[datetime] = None
    snippet: Optional[str] = None
    sentiment: str = "neutral"
    sentiment_score: Optional[float] = None


# ── CAM Report ────────────────────────────────────────────
class CAMReportRequest(BaseModel):
    company_id: str


class CAMReportOut(BaseModel):
    id: str
    company_id: str
    title: Optional[str] = None
    status: str
    executive_summary: Optional[str] = None
    word_file_path: Optional[str] = None
    pdf_file_path: Optional[str] = None
    generated_at: datetime


# ── Due Diligence Notes ──────────────────────────────────
class DueDiligenceNoteCreate(BaseModel):
    company_id: str
    cam_report_id: Optional[str] = None
    author: str
    category: str = "other"
    content: str


class DueDiligenceNoteOut(DueDiligenceNoteCreate):
    id: str
    created_at: datetime


# ── Analysis ──────────────────────────────────────────────
class CompanyAnalysisOut(BaseModel):
    company: CompanyOut
    financials: list[FinancialRecordOut] = []
    risk_score: Optional[RiskScoreOut] = None
    litigation: list[LitigationOut] = []
    news: list[NewsArticleOut] = []
