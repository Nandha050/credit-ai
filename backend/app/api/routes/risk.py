"""API Routes — Risk Scoring (MongoDB / Motor)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.database import get_db
from app.models.orm import make_risk_score
from app.models.schemas import _mongo_to_out
from app.services.risk_scorer import RiskScorer
from app.services.openai_research import OpenAIResearchEngine

router = APIRouter()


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

    # ── Sector analysis via OpenAI ──
    sector_risk = await research_engine.analyze_sector(payload.sector)

    # ── GST analysis from extracted text ──
    gst_analysis = None
    if payload.gst_documents:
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

    # ── Bank statement analysis ──
    banking_analysis = None
    if payload.bank_statements:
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

    # Extract risk_flags list from mca_data dict for score_character
    mca_flags_list = (
        mca_data.get("risk_flags", []) if isinstance(mca_data, dict) else []
    )

    result = await scorer.compute(
        financials=payload.financials,
        litigation=payload.litigation,
        news_sentiment=payload.news_sentiment,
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
