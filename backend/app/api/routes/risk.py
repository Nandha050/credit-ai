"""API Routes — Risk Scoring."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.schemas import RiskScoreOut
from app.services.risk_scorer import RiskScorer
from app.services.sector_risk_analyzer import SectorRiskAnalyzer
from app.services.gst_analyzer import GSTAnalyzer
from app.services.bank_statement_analyzer import BankStatementAnalyzer
from app.services.mca_ecourts_checker import MCAChecker, ECourtsChecker, RegulatoryChecker

router = APIRouter()


class RiskScoreRequest(BaseModel):
    company_id: str
    financials: dict = {}
    litigation: list[dict] = []
    news_sentiment: str = "neutral"
    sector: str = "other"
    collateral_data: dict | None = None
    due_diligence_notes: list[dict] = []
    gst_documents: list[str] = []       # extracted text from GST docs
    bank_statements: list[str] = []     # extracted text from bank statements
    company_name: str = ""
    promoter_names: list[str] = []
    requested_amount: float = 0.0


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

    # ── Run GST analysis if documents available ──
    gst_analysis = None
    if payload.gst_documents:
        gst = GSTAnalyzer()
        gst_analysis = gst.full_analysis(payload.gst_documents)

    # ── Run bank statement analysis ──
    banking_analysis = None
    if payload.bank_statements:
        bsa = BankStatementAnalyzer()
        banking_analysis = bsa.full_analysis(payload.bank_statements)

    # ── Run MCA / eCourts / regulatory checks ──
    mca_data = None
    ecourts_data = None
    cibil_data = None
    if payload.company_name:
        mca = MCAChecker()
        mca_data = await mca.search_mca_filings(
            payload.company_name, payload.promoter_names
        )
        ecourts = ECourtsChecker()
        ecourts_data = await ecourts.search_ecourts(
            payload.company_name, payload.promoter_names
        )
        regulatory = RegulatoryChecker()
        cibil_data = await regulatory.check_cibil_indicators(
            payload.company_name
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
        mca_flags=mca_data,
        cibil_data=cibil_data,
        requested_amount=payload.requested_amount,
    )

    result["company_id"] = payload.company_id
    result["gst_analysis"] = gst_analysis
    result["banking_analysis"] = banking_analysis
    result["mca_data"] = mca_data
    result["ecourts_data"] = ecourts_data
    result["cibil_data"] = cibil_data

    # TODO: persist to DB

    return result
