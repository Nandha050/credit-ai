"""API Routes — CAM Report Generation (MongoDB / Motor)."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.models.database import get_db
from app.models.orm import make_cam_report
from app.models.schemas import CAMReportRequest, CAMReportOut, _mongo_to_out
from app.services.cam_generator import CAMGenerator
from app.services.llm_summarizer import LLMSummarizer

router = APIRouter()


def _safe_float(val, default: float = 0.0) -> float:
    """Convert a value to float, stripping commas / currency symbols."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(str(val).replace(",", "").replace("₹", "").strip())
    except (ValueError, TypeError):
        return default


@router.post("/generate-cam", response_model=CAMReportOut)
async def generate_cam(payload: CAMReportRequest):
    """Generate a Credit Appraisal Memo for a company."""
    db = get_db()
    company_id = payload.company_id

    # Load company from Mongo
    company = await db.companies.find_one({"_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company not found. Register it first.")

    company_data = {
        "name": company["name"],
        "cin": company.get("cin", ""),
        "industry": company.get("industry", "N/A"),
        "sector": company.get("sector", "N/A"),
        "promoter_names": company.get("promoter_names", []),
    }

    # Load ALL financial records and aggregate best values across records
    fin_cursor = db.financial_records.find({"company_id": company_id}).sort("fiscal_year", -1)
    fin_records = await fin_cursor.to_list(length=100)

    if fin_records:
        # Aggregate: take the best non-null/non-zero value for each field
        def _best(field: str) -> float:
            for rec in fin_records:
                v = _safe_float(rec.get(field))
                if v != 0.0:
                    return v
            return 0.0

        financials_data = {
            "fiscal_year": fin_records[0].get("fiscal_year", "N/A"),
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
        }
    else:
        financials_data = {
            "fiscal_year": "N/A", "revenue": 0, "ebitda": 0, "net_profit": 0,
            "total_assets": 0, "total_liabilities": 0, "equity": 0,
            "current_ratio": 0, "debt_equity_ratio": 0, "interest_coverage": 0,
            "net_profit_margin": 0, "return_on_equity": 0, "return_on_assets": 0,
        }

    # Load latest risk score
    rs = await db.risk_scores.find_one(
        {"company_id": company_id},
        sort=[("scored_at", -1)],
    )

    if rs:
        risk_data = {
            "overall_score": _safe_float(rs.get("overall_score")),
            "risk_grade": rs.get("risk_grade", "N/A"),
            "character_score": _safe_float(rs.get("character_score")),
            "capacity_score": _safe_float(rs.get("capacity_score")),
            "capital_score": _safe_float(rs.get("capital_score")),
            "collateral_score": _safe_float(rs.get("collateral_score")),
            "conditions_score": _safe_float(rs.get("conditions_score")),
            "recommended_amount": _safe_float(rs.get("recommended_amount")),
            "recommended_rate": _safe_float(rs.get("recommended_rate")),
            "recommended_tenure": rs.get("recommended_tenure") or 0,
            "decision": rs.get("decision", "under_review"),
            "explanation": rs.get("explanation", ""),
            "decision_explanation": rs.get("decision_explanation", ""),
            "loan_limit_methodology": rs.get("loan_limit_methodology", ""),
            "shap_values": rs.get("shap_values", {}),
            "feature_importance": rs.get("feature_importance", []),
        }
    else:
        risk_data = {
            "overall_score": 0, "risk_grade": "N/A",
            "character_score": 0, "capacity_score": 0, "capital_score": 0,
            "collateral_score": 0, "conditions_score": 0,
            "recommended_amount": 0, "recommended_rate": 0, "recommended_tenure": 0,
            "decision": "under_review", "explanation": "No risk score computed yet.",
            "decision_explanation": "", "loan_limit_methodology": "",
            "shap_values": {}, "feature_importance": [],
        }

    # Load GST analysis
    gst_row = await db.gst_analysis.find_one(
        {"company_id": company_id},
        sort=[("analyzed_at", -1)],
    )
    gst_analysis = {
        "itc_mismatch_pct": _safe_float(gst_row.get("itc_mismatch_pct")) if gst_row else 0,
        "revenue_consistent": gst_row.get("revenue_consistent", True) if gst_row else True,
        "circular_trading_risk": gst_row.get("circular_trading_risk", False) if gst_row else False,
        "risk_summary": "GST data loaded from DB." if gst_row else "No GST analysis available.",
    }

    # Load banking analysis
    bank_row = await db.banking_analysis.find_one(
        {"company_id": company_id},
        sort=[("analyzed_at", -1)],
    )
    banking_analysis = {
        "banking_health_score": _safe_float(bank_row.get("banking_health_score")) if bank_row else 0,
        "average_bank_balance": _safe_float(bank_row.get("average_bank_balance")) if bank_row else 0,
        "cheque_return_ratio": _safe_float(bank_row.get("cheque_return_ratio")) if bank_row else 0,
        "circular_transactions_detected": bank_row.get("circular_transactions_detected", False) if bank_row else False,
    }

    # Placeholder regulatory data
    mca_data = {"results": [], "risk_flags": []}
    ecourts_data = {"cases": [], "total_found": 0}
    cibil_data = {"indicators": [], "ratings_found": [], "negative_indicators": 0}

    # Load due-diligence notes
    dd_cursor = db.due_diligence_notes.find({"company_id": company_id})
    dd_docs = await dd_cursor.to_list(length=500)
    dd_notes = [
        {"author": n.get("author"), "category": n.get("category"), "content": n.get("content")}
        for n in dd_docs
    ]

    # Load litigation from MongoDB
    lit_cursor = db.litigation_cases.find({"company_id": company_id})
    lit_docs = await lit_cursor.to_list(length=200)
    litigation_list = [
        {
            "case_type": c.get("case_type", "civil"),
            "summary": c.get("summary", ""),
            "risk_impact": c.get("risk_impact", "medium"),
            "status": c.get("status", "unknown"),
            "court": c.get("court", ""),
        }
        for c in lit_docs
    ]

    # Load news from MongoDB
    news_cursor = db.news_articles.find({"company_id": company_id}).sort("created_at", -1)
    news_docs = await news_cursor.to_list(length=50)
    news_list = [
        {
            "title": n.get("title", ""),
            "source": n.get("source", ""),
            "sentiment": n.get("sentiment", "neutral"),
            "snippet": n.get("snippet", ""),
        }
        for n in news_docs
    ]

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
            "research_summary": "Research data available via API.",
        })
    except Exception:
        executive_summary = "Executive summary generation pending (LLM key not configured)."

    # Generate report
    generator = CAMGenerator()
    paths = await generator.generate({
        "company": company_data,
        "financials": [financials_data],
        "risk_score": risk_data,
        "litigation": litigation_list,
        "news": news_list,
        "sector_risk": {"sector": company_data.get("sector", "N/A"), "adjusted_risk": 0.45, "risk_label": "medium"},
        "executive_summary": executive_summary,
        "due_diligence_notes": dd_notes,
        "gst_analysis": gst_analysis,
        "banking_analysis": banking_analysis,
        "mca_data": mca_data,
        "ecourts_data": ecourts_data,
        "cibil_data": cibil_data,
    })

    # Persist CAM report to Mongo
    cam_doc = make_cam_report(
        company_id=company_id,
        risk_score_id=rs["_id"] if rs else None,
        title=f"CAM — {company_data['name']}",
        status="ready",
        executive_summary=executive_summary,
        company_profile=company_data,
        financial_analysis=financials_data,
        risk_analysis=risk_data,
        word_file_path=paths["word_path"],
        pdf_file_path=paths.get("pdf_path"),
    )
    await db.cam_reports.insert_one(cam_doc)

    return CAMReportOut(
        id=cam_doc["_id"],
        company_id=company_id,
        title=cam_doc["title"],
        status="ready",
        executive_summary=executive_summary,
        word_file_path=paths["word_path"],
        pdf_file_path=paths.get("pdf_path"),
        generated_at=cam_doc["generated_at"],
    )


@router.get("/cam-reports/{company_id}")
async def list_cam_reports(company_id: str):
    """List all CAM reports for a company."""
    db = get_db()
    cursor = db.cam_reports.find({"company_id": company_id}).sort("generated_at", -1)
    reports = await cursor.to_list(length=100)
    return [
        CAMReportOut(
            id=r["_id"],
            company_id=r.get("company_id", company_id),
            title=r.get("title"),
            status=r.get("status", "ready"),
            executive_summary=r.get("executive_summary"),
            word_file_path=r.get("word_file_path"),
            pdf_file_path=r.get("pdf_file_path"),
            generated_at=r["generated_at"],
        )
        for r in reports
    ]


@router.get("/cam-report/download/{report_id}")
async def download_cam(report_id: str, format: str = "pdf"):
    """Download a CAM report file. Query param `format`: `pdf` or `docx`."""
    db = get_db()
    report = await db.cam_reports.find_one({"_id": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    file_path = report.get("pdf_file_path") if format == "pdf" else report.get("word_file_path")
    if not file_path:
        raise HTTPException(status_code=404, detail=f"No {format} file available.")

    return FileResponse(
        path=file_path,
        media_type="application/pdf" if format == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=Path(file_path).name,
    )
