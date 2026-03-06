"""API Routes — Company Analysis (MongoDB / Motor)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError

from app.models.database import get_db
from app.models.orm import make_company, make_financial_record
from app.models.schemas import (
    CompanyCreate, CompanyOut, CompanyAnalysisOut,
    FinancialRecordOut, RiskScoreOut, LitigationOut, NewsArticleOut,
    _mongo_to_out,
)

router = APIRouter()


@router.post("/companies", response_model=CompanyOut)
async def create_company(payload: CompanyCreate):
    """Register a new company for analysis."""
    db = get_db()

    # If CIN is provided, check for existing (find-or-update)
    if payload.cin:
        existing = await db.companies.find_one({"cin": payload.cin})
        if existing:
            update_data = {
                k: v for k, v in payload.model_dump(exclude_unset=True).items()
                if v is not None
            }
            if update_data:
                await db.companies.update_one(
                    {"_id": existing["_id"]},
                    {"$set": update_data},
                )
                existing.update(update_data)
            return CompanyOut(**_mongo_to_out(existing))

    doc = make_company(**payload.model_dump())
    try:
        await db.companies.insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Company with duplicate key already exists: {exc}",
        )
    return CompanyOut(**_mongo_to_out(doc))


@router.get("/companies", response_model=list[CompanyOut])
async def list_companies():
    """List all registered companies."""
    db = get_db()
    cursor = db.companies.find().sort("created_at", -1)
    docs = await cursor.to_list(length=500)
    return [CompanyOut(**_mongo_to_out(d)) for d in docs]


@router.get("/companies/{company_id}", response_model=CompanyOut)
async def get_company(company_id: str):
    """Get a single company by ID."""
    db = get_db()
    company = await db.companies.find_one({"_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
    return CompanyOut(**_mongo_to_out(company))


@router.get("/company-analysis/{company_id}", response_model=CompanyAnalysisOut)
async def get_company_analysis(company_id: str):
    """Get comprehensive analysis for a company."""
    db = get_db()

    company = await db.companies.find_one({"_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    # Financials
    fin_cursor = db.financial_records.find(
        {"company_id": company_id}
    ).sort("fiscal_year", -1)
    financials = await fin_cursor.to_list(length=100)

    # If no FinancialRecord docs, build from document parsed_data
    if not financials:
        doc_cursor = db.documents.find({"company_id": company_id})
        raw_docs = await doc_cursor.to_list(length=100)
        for raw_doc in raw_docs:
            pd = raw_doc.get("parsed_data")
            if pd and isinstance(pd, dict):
                fin_data = pd.get("financials", {})
                if fin_data and any(fin_data.get(k) for k in ("revenue", "total_assets", "net_profit")):
                    fr = make_financial_record(
                        company_id=company_id,
                        document_id=raw_doc["_id"],
                        fiscal_year=fin_data.get("fiscal_year", "FY2024-25"),
                        revenue=fin_data.get("revenue"),
                        ebitda=fin_data.get("ebitda"),
                        net_profit=fin_data.get("net_profit"),
                        total_assets=fin_data.get("total_assets"),
                        total_liabilities=fin_data.get("total_liabilities"),
                        equity=fin_data.get("equity"),
                        current_ratio=fin_data.get("current_ratio"),
                        debt_equity_ratio=fin_data.get("debt_equity_ratio"),
                        interest_coverage=fin_data.get("interest_coverage"),
                        net_profit_margin=fin_data.get("net_profit_margin"),
                        return_on_equity=fin_data.get("return_on_equity"),
                        return_on_assets=fin_data.get("return_on_assets"),
                        current_assets=fin_data.get("current_assets"),
                        fixed_assets=fin_data.get("fixed_assets"),
                        current_liabilities=fin_data.get("current_liabilities"),
                        long_term_debt=fin_data.get("long_term_debt"),
                        operating_cash_flow=fin_data.get("operating_cash_flow"),
                        raw_data=fin_data,
                    )
                    await db.financial_records.insert_one(fr)
                    financials.append(fr)

    # Latest risk score
    risk_score = await db.risk_scores.find_one(
        {"company_id": company_id},
        sort=[("scored_at", -1)],
    )

    # Litigation
    litigation = await db.litigation_cases.find(
        {"company_id": company_id}
    ).to_list(length=500)

    # News
    news = await db.news_articles.find(
        {"company_id": company_id}
    ).to_list(length=500)

    return CompanyAnalysisOut(
        company=CompanyOut(**_mongo_to_out(company)),
        financials=[FinancialRecordOut(**_mongo_to_out(f)) for f in financials],
        risk_score=RiskScoreOut(**_mongo_to_out(risk_score)) if risk_score else None,
        litigation=[LitigationOut(**_mongo_to_out(l)) for l in litigation],
        news=[NewsArticleOut(**_mongo_to_out(n)) for n in news],
    )
