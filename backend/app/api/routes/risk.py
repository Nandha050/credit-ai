"""API Routes — Risk Scoring (MongoDB / Motor)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.database import get_db
from app.models.orm import make_risk_score
from app.models.schemas import _mongo_to_out
from app.services.risk_scorer import RiskScorer
from app.services.openai_research import OpenAIResearchEngine

logger = logging.getLogger(__name__)
router = APIRouter()


def _safe_float(val, default: float = 0.0) -> float:
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(str(val).replace(",", "").replace("₹", "").strip())
    except (ValueError, TypeError):
        return default


class RiskScoreRequest(BaseModel):
    company_id: str
    financials: dict = {}
    litigation: list[dict] = []
    news_sentiment: str = "neutral"
    sector: str = "other"
    collateral_data: dict | None = None
    due_diligence_notes: list[dict] = []
    gst_documents: list[str] = []
    bank_statements: list[str] = []
    company_name: str = ""
    promoter_names: list[str] = []
    requested_amount: float = 0.0


@router.get("/risk-score/{company_id}")
async def get_risk_score(company_id: str):
    """Retrieve the latest risk score for a company."""
    db = get_db()
    score = await db.risk_scores.find_one(
        {"company_id": company_id},
        sort=[("scored_at", -1)],
    )
    if not score:
        raise HTTPException(status_code=404, detail="Risk score not found.")
    return _mongo_to_out(score)


@router.post("/risk-score")
async def compute_risk_score(payload: RiskScoreRequest):
    """Compute a new risk score for a company."""
    db = get_db()
    scorer = RiskScorer()
    research_engine = OpenAIResearchEngine()

    # ── Load financials from DB if payload is empty/incomplete ──
    financials = dict(payload.financials)
    key_fields = ("revenue", "total_assets", "net_profit", "ebitda")
    has_any = any(_safe_float(financials.get(k)) != 0.0 for k in key_fields)

    if not has_any:
        logger.info("Payload financials empty — loading from DB for %s", payload.company_id)
        fin_cursor = db.financial_records.find(
            {"company_id": payload.company_id}
        ).sort("fiscal_year", -1)
        fin_records = await fin_cursor.to_list(length=100)

        if fin_records:
            def _best(field: str) -> float:
                for rec in fin_records:
                    v = _safe_float(rec.get(field))
                    if v != 0.0:
                        return v
                return 0.0

            financials = {
                "revenue": _best("revenue"),
                "ebitda": _best("ebitda"),
                "net_profit": _best("net_profit"),
                "total_assets": _best("total_assets"),
                "total_liabilities": _best("total_liabilities"),
                "equity": _best("equity"),
                "current_ratio": _best("current_ratio"),
                "debt_equity_ratio": _best("debt_equity_ratio"),
                "interest_coverage": _best("interest_coverage"),
                "net_profit_margin": _best("net_profit_margin"),
                "return_on_equity": _best("return_on_equity"),
                "return_on_assets": _best("return_on_assets"),
                "operating_cash_flow": _best("operating_cash_flow"),
            }
            logger.info("Loaded financials from DB: revenue=%s, ebitda=%s",
                        financials.get("revenue"), financials.get("ebitda"))

    # ── Load litigation & news from DB ──
    litigation = list(payload.litigation)
    news_sentiment = payload.news_sentiment

    if not litigation:
        lit_cursor = db.litigation_cases.find({"company_id": payload.company_id})
        lit_docs = await lit_cursor.to_list(length=200)
        litigation = [
            {
                "case_type": c.get("case_type", "civil"),
                "summary": c.get("summary", ""),
                "risk_impact": c.get("risk_impact", "medium"),
            }
            for c in lit_docs
        ]

    if news_sentiment == "neutral":
        news_cursor = db.news_articles.find({"company_id": payload.company_id})
        news_docs = await news_cursor.to_list(length=100)
        if news_docs:
            sentiments = [n.get("sentiment", "neutral") for n in news_docs]
            neg = sum(1 for s in sentiments if s == "negative")
            pos = sum(1 for s in sentiments if s == "positive")
            if neg > pos:
                news_sentiment = "negative"
            elif pos > neg:
                news_sentiment = "positive"

    # ── Sector analysis via OpenAI ──
    sector_risk = await research_engine.analyze_sector(payload.sector)

    # ── GST analysis: load from DB first, then fallback to text analysis ──
    gst_analysis = None
    gst_row = await db.gst_analysis.find_one(
        {"company_id": payload.company_id},
        sort=[("analyzed_at", -1)],
    )
    if gst_row:
        gst_analysis = {
            "overall_gst_risk": "critical" if gst_row.get("circular_trading_risk") else (
                "high" if _safe_float(gst_row.get("itc_mismatch_pct")) > 10 else "low"
            ),
            "itc_mismatch_pct": _safe_float(gst_row.get("itc_mismatch_pct")),
            "circular_trading_risk": gst_row.get("circular_trading_risk", False),
            "revenue_consistent": gst_row.get("revenue_consistent", True),
            "risk_flags": [],
        }
    elif payload.gst_documents:
        gst_text = "\n".join(payload.gst_documents)
        gst_analysis = {
            "overall_gst_risk": "low",
            "gst_documents_analyzed": len(payload.gst_documents),
            "risk_flags": [],
        }
        gst_lower = gst_text.lower()
        if any(kw in gst_lower for kw in ["mismatch", "circular", "itc fraud", "fake invoice"]):
            gst_analysis["overall_gst_risk"] = "critical"
            gst_analysis["risk_flags"].append("GST irregularities detected in documents.")
        elif any(kw in gst_lower for kw in ["discrepancy", "difference", "variance", "excess claim"]):
            gst_analysis["overall_gst_risk"] = "high"
            gst_analysis["risk_flags"].append("GST discrepancies found in filings.")

    # ── Bank statement analysis: load from DB first ──
    banking_analysis = None
    bank_row = await db.banking_analysis.find_one(
        {"company_id": payload.company_id},
        sort=[("analyzed_at", -1)],
    )
    if bank_row:
        banking_analysis = {
            "banking_health_score": _safe_float(bank_row.get("banking_health_score"), 70),
            "average_bank_balance": _safe_float(bank_row.get("average_bank_balance")),
            "cheque_return_ratio": _safe_float(bank_row.get("cheque_return_ratio")),
        }
    elif payload.bank_statements:
        bank_text = "\n".join(payload.bank_statements)
        banking_analysis = {"banking_health_score": 70}
        bank_lower = bank_text.lower()
        if any(kw in bank_lower for kw in ["bounce", "dishonour", "insufficient", "overdrawn"]):
            banking_analysis["banking_health_score"] = 35
        elif any(kw in bank_lower for kw in ["emi delay", "irregular", "low balance"]):
            banking_analysis["banking_health_score"] = 50

    # ── Regulatory research via OpenAI ──
    mca_data = None
    ecourts_data = None
    cibil_data = None
    if payload.company_name:
        try:
            reg_result = await research_engine.research_regulatory(
                payload.company_name, payload.sector
            )
            mca_data = reg_result.get("mca_data", {})
            ecourts_data = reg_result.get("ecourts_data", {})
            cibil_data = reg_result.get("cibil_data", {})
        except Exception:
            pass

    mca_flags_list = (
        mca_data.get("risk_flags", []) if isinstance(mca_data, dict) else []
    )

    result = await scorer.compute(
        financials=financials,
        litigation=litigation,
        news_sentiment=news_sentiment,
        sector_risk=sector_risk,
        collateral_data=payload.collateral_data,
        due_diligence_notes=payload.due_diligence_notes,
        gst_analysis=gst_analysis,
        banking_health=banking_analysis,
        mca_flags=mca_flags_list,
        cibil_data=cibil_data,
        requested_amount=payload.requested_amount,
    )

    result["company_id"] = payload.company_id
    result["gst_analysis"] = gst_analysis
    result["banking_analysis"] = banking_analysis
    result["mca_data"] = mca_data
    result["ecourts_data"] = ecourts_data
    result["cibil_data"] = cibil_data

    # Persist risk score to Mongo
    risk_doc = make_risk_score(
        company_id=payload.company_id,
        overall_score=result.get("overall_score", 0),
        risk_grade=result.get("risk_grade"),
        character_score=result.get("character_score"),
        capacity_score=result.get("capacity_score"),
        capital_score=result.get("capital_score"),
        collateral_score=result.get("collateral_score"),
        conditions_score=result.get("conditions_score"),
        recommended_amount=result.get("recommended_amount"),
        recommended_rate=result.get("recommended_rate"),
        recommended_tenure=result.get("recommended_tenure"),
        decision=result.get("decision", "under_review"),
        shap_values=result.get("shap_values", {}),
        feature_importance=result.get("feature_importance", []),
        explanation=result.get("explanation"),
        decision_explanation=result.get("decision_explanation"),
        loan_limit_methodology=result.get("loan_limit_methodology"),
        risk_reasons=result.get("risk_reasons", []),
        gst_risk_flag=bool(gst_analysis and gst_analysis.get("circular_trading_risk")),
        banking_health_score=(
            banking_analysis.get("banking_health_score") if banking_analysis else None
        ),
        mca_flag_count=(
            len(mca_data.get("risk_flags", [])) if mca_data else 0
        ),
    )
    await db.risk_scores.insert_one(risk_doc)
    result["id"] = risk_doc["_id"]
    result["scored_at"] = str(risk_doc["scored_at"])

    return result
