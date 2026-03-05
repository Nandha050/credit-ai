"""API Routes — Risk Scoring."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.schemas import RiskScoreOut
from app.services.risk_scorer import RiskScorer
from app.services.sector_risk_analyzer import SectorRiskAnalyzer

router = APIRouter()


class RiskScoreRequest(BaseModel):
    company_id: str
    financials: dict = {}
    litigation: list[dict] = []
    news_sentiment: str = "neutral"
    sector: str = "other"
    collateral_data: dict | None = None


@router.get("/risk-score/{company_id}")
async def get_risk_score(company_id: str):
    """Retrieve the latest risk score for a company.

    **Response:**
    ```json
    {
      "overall_score": 72.5,
      "risk_grade": "A",
      "character_score": 65.0,
      "capacity_score": 80.0,
      "capital_score": 75.0,
      "collateral_score": 50.0,
      "conditions_score": 70.0,
      "recommended_amount": 25000000,
      "recommended_rate": 11.0,
      "recommended_tenure": 60,
      "decision": "approve",
      "explanation": "...",
      "shap_values": { ... },
      "feature_importance": [ ... ]
    }
    ```
    """
    # TODO: fetch from DB
    raise HTTPException(status_code=404, detail="Risk score not found.")


@router.post("/risk-score")
async def compute_risk_score(payload: RiskScoreRequest):
    """Compute a new risk score for a company.

    **Request:**
    ```json
    {
      "company_id": "uuid",
      "financials": { "revenue": 100000000, "net_profit": 8000000, ... },
      "litigation": [ ... ],
      "news_sentiment": "neutral",
      "sector": "Manufacturing"
    }
    ```
    """
    scorer = RiskScorer()
    analyzer = SectorRiskAnalyzer()

    sector_risk = await analyzer.analyze(payload.sector)

    result = await scorer.compute(
        financials=payload.financials,
        litigation=payload.litigation,
        news_sentiment=payload.news_sentiment,
        sector_risk=sector_risk,
        collateral_data=payload.collateral_data,
    )

    result["company_id"] = payload.company_id

    # TODO: persist to DB

    return result
