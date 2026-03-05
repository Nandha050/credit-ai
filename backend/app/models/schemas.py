"""Pydantic schemas for request / response validation."""

from __future__ import annotations

import uuid
from datetime import datetime, date
from typing import Optional

from pydantic import BaseModel, Field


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
    id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ── Document ─────────────────────────────────────────────
class DocumentUploadResponse(BaseModel):
    id: uuid.UUID
    file_name: str
    doc_type: str
    status: str


class DocumentOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    file_name: str
    doc_type: str
    status: str
    uploaded_at: datetime
    parsed_data: dict = {}

    class Config:
        from_attributes = True


# ── Financial Record ─────────────────────────────────────
class FinancialRecordOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    fiscal_year: str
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

    class Config:
        from_attributes = True


# ── Risk Score ────────────────────────────────────────────
class RiskScoreOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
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
    scored_at: datetime

    class Config:
        from_attributes = True


# ── Litigation ────────────────────────────────────────────
class LitigationOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    case_number: Optional[str] = None
    court: Optional[str] = None
    case_type: Optional[str] = None
    status: str = "unknown"
    summary: Optional[str] = None
    risk_impact: str = "medium"
    source_url: Optional[str] = None

    class Config:
        from_attributes = True


# ── News ──────────────────────────────────────────────────
class NewsArticleOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    title: str
    source: Optional[str] = None
    url: Optional[str] = None
    published_at: Optional[datetime] = None
    snippet: Optional[str] = None
    sentiment: str = "neutral"
    sentiment_score: Optional[float] = None

    class Config:
        from_attributes = True


# ── CAM Report ────────────────────────────────────────────
class CAMReportRequest(BaseModel):
    company_id: uuid.UUID


class CAMReportOut(BaseModel):
    id: uuid.UUID
    company_id: uuid.UUID
    title: Optional[str] = None
    status: str
    executive_summary: Optional[str] = None
    word_file_path: Optional[str] = None
    pdf_file_path: Optional[str] = None
    generated_at: datetime

    class Config:
        from_attributes = True


# ── Due Diligence Notes ──────────────────────────────────
class DueDiligenceNoteCreate(BaseModel):
    company_id: uuid.UUID
    cam_report_id: Optional[uuid.UUID] = None
    author: str
    category: str = "other"
    content: str


class DueDiligenceNoteOut(DueDiligenceNoteCreate):
    id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ── Analysis ──────────────────────────────────────────────
class CompanyAnalysisOut(BaseModel):
    company: CompanyOut
    financials: list[FinancialRecordOut] = []
    risk_score: Optional[RiskScoreOut] = None
    litigation: list[LitigationOut] = []
    news: list[NewsArticleOut] = []
