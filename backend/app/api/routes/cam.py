"""API Routes — CAM Report Generation."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.models.schemas import CAMReportRequest, CAMReportOut
from app.services.cam_generator import CAMGenerator
from app.services.risk_scorer import RiskScorer
from app.services.llm_summarizer import LLMSummarizer

router = APIRouter()


@router.post("/generate-cam", response_model=CAMReportOut)
async def generate_cam(payload: CAMReportRequest):
    """Generate a Credit Appraisal Memo for a company.

    **Request:**
    ```json
    { "company_id": "uuid" }
    ```

    **Response:**
    ```json
    {
      "id": "uuid",
      "company_id": "uuid",
      "title": "CAM — Acme Corp",
      "status": "ready",
      "executive_summary": "...",
      "word_file_path": "/reports/CAM_Acme_20250101.docx",
      "pdf_file_path": "/reports/CAM_Acme_20250101.pdf",
      "generated_at": "2025-01-01T00:00:00Z"
    }
    ```
    """
    # TODO: load real data from DB
    # For demo, use placeholder data
    company_data = {
        "name": "Demo Company",
        "cin": "U12345MH2020PLC123456",
        "industry": "Manufacturing",
        "sector": "Steel",
        "promoter_names": ["Promoter A"],
    }

    financials_data = {
        "fiscal_year": "2024-25",
        "revenue": 100_000_000,
        "ebitda": 15_000_000,
        "net_profit": 8_000_000,
        "total_assets": 200_000_000,
        "total_liabilities": 120_000_000,
        "equity": 80_000_000,
        "current_ratio": 1.5,
        "debt_equity_ratio": 1.5,
        "interest_coverage": 3.2,
        "net_profit_margin": 0.08,
        "return_on_equity": 0.10,
        "return_on_assets": 0.04,
    }

    risk_data = {
        "overall_score": 65.0,
        "risk_grade": "A",
        "character_score": 70.0,
        "capacity_score": 68.0,
        "capital_score": 62.0,
        "collateral_score": 50.0,
        "conditions_score": 65.0,
        "recommended_amount": 25_000_000,
        "recommended_rate": 11.0,
        "recommended_tenure": 60,
        "decision": "approve",
        "explanation": "The company shows moderate financial health with adequate debt service capacity.",
        "decision_explanation": "Approved based on strong capacity and capital scores "
                                "despite moderate collateral coverage.",
        "loan_limit_methodology": "DSCR-based limit: ₹30,000,000 (DSCR 2.1× at 11%). "
                                  "Revenue-based limit: ₹25,000,000 (25% of annual revenue). "
                                  "Final limit: conservative of the two.",
        "shap_values": {},
        "feature_importance": [],
    }

    # Placeholder due-diligence / regulatory data for demo
    gst_analysis = {
        "itc_mismatch_pct": 4.2,
        "revenue_consistent": True,
        "circular_trading_risk": False,
        "risk_summary": "GST filings are consistent with reported revenue.",
    }
    banking_analysis = {
        "banking_health_score": 78.0,
        "average_bank_balance": 5_200_000,
        "cheque_return_ratio": 1.2,
        "circular_transactions_detected": False,
    }
    mca_data = {"results": [], "risk_flags": []}
    ecourts_data = {"cases": [], "total_found": 0}
    cibil_data = {"indicators": [], "ratings_found": [], "negative_indicators": 0}

    # Generate executive summary via LLM
    summarizer = LLMSummarizer()
    try:
        executive_summary = await summarizer.generate_executive_summary({
            "company_name": company_data["name"],
            "industry": company_data["industry"],
            "risk_score": risk_data["overall_score"],
            "risk_grade": risk_data["risk_grade"],
            "decision": risk_data["decision"],
            "recommended_amount": risk_data["recommended_amount"],
            "financial_summary": str(financials_data),
            "research_summary": "No research data available for demo.",
        })
    except Exception:
        executive_summary = "Executive summary generation pending (LLM key not configured)."

    # Generate report
    generator = CAMGenerator()
    paths = await generator.generate({
        "company": company_data,
        "financials": [financials_data],
        "risk_score": risk_data,
        "litigation": [],
        "news": [],
        "sector_risk": {"sector": "Steel", "adjusted_risk": 0.45, "risk_label": "medium"},
        "executive_summary": executive_summary,
        "due_diligence_notes": [],
        "gst_analysis": gst_analysis,
        "banking_analysis": banking_analysis,
        "mca_data": mca_data,
        "ecourts_data": ecourts_data,
        "cibil_data": cibil_data,
    })

    report_id = uuid.uuid4()
    return CAMReportOut(
        id=report_id,
        company_id=payload.company_id,
        title=f"CAM — {company_data['name']}",
        status="ready",
        executive_summary=executive_summary,
        word_file_path=paths["word_path"],
        pdf_file_path=paths.get("pdf_path"),
        generated_at=datetime.utcnow(),
    )


@router.get("/cam-reports/{company_id}")
async def list_cam_reports(company_id: str):
    """List all CAM reports for a company."""
    # TODO: query DB
    return []


@router.get("/cam-report/download/{report_id}")
async def download_cam(report_id: str, format: str = "pdf"):
    """Download a CAM report file.

    Query param `format`: `pdf` or `docx`.
    """
    # TODO: look up file path from DB
    raise HTTPException(status_code=404, detail="Report not found.")
