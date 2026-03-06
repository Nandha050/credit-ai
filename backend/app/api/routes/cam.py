"""API Routes — CAM Report Generation (MongoDB / Motor)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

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

    # Load ALL financial records and merge them into one consolidated view
    fin_cursor = db.financial_records.find({"company_id": company_id})
    fin_list = await fin_cursor.to_list(length=100)

    if fin_list:
        # Merge all records — prefer non-zero / non-None values
        # Check both top-level fields and raw_data subdicts
        merged: dict[str, Any] = {}
        financial_keys = [
            "fiscal_year", "revenue", "ebitda", "net_profit",
            "total_assets", "total_liabilities", "equity",
            "current_ratio", "debt_equity_ratio", "interest_coverage",
            "net_profit_margin", "return_on_equity", "return_on_assets",
            "current_assets", "current_liabilities", "long_term_debt",
            "inventory", "receivables", "payables",
            "operating_cash_flow", "depreciation", "interest_expense",
            "cost_of_goods", "share_capital", "reserves_surplus",
        ]
        for key in financial_keys:
            for fin in fin_list:
                # Check top-level first
                val = fin.get(key)
                if val is not None and _safe_float(val) != 0:
                    merged[key] = val
                    break
                # Fallback: check raw_data
                raw = fin.get("raw_data", {})
                if raw:
                    val = raw.get(key)
                    if val is not None and _safe_float(val) != 0:
                        merged[key] = val
                        break

        # Compute equity from share_capital + reserves if not directly available
        if not merged.get("equity"):
            sc = _safe_float(merged.get("share_capital"))
            rs = _safe_float(merged.get("reserves_surplus"))
            if sc or rs:
                merged["equity"] = sc + rs

        # Recompute ratios from merged data
        revenue = _safe_float(merged.get("revenue"))
        net_profit = _safe_float(merged.get("net_profit"))
        total_assets = _safe_float(merged.get("total_assets"))
        equity = _safe_float(merged.get("equity"))
        total_liabilities = _safe_float(merged.get("total_liabilities"))
        current_assets = _safe_float(merged.get("current_assets"))
        current_liabilities = _safe_float(merged.get("current_liabilities"))
        ebitda = _safe_float(merged.get("ebitda"))
        interest_expense = _safe_float(merged.get("interest_expense"))
        long_term_debt = _safe_float(merged.get("long_term_debt"))

        financials_data = {
            "fiscal_year": merged.get("fiscal_year", "N/A"),
            "revenue": revenue,
            "ebitda": ebitda,
            "net_profit": net_profit,
            "total_assets": total_assets,
            "total_liabilities": total_liabilities,
            "equity": equity,
            "current_ratio": (current_assets / current_liabilities) if current_liabilities else _safe_float(merged.get("current_ratio")),
            "debt_equity_ratio": (long_term_debt / equity) if equity else _safe_float(merged.get("debt_equity_ratio")),
            "interest_coverage": (ebitda / interest_expense) if interest_expense else _safe_float(merged.get("interest_coverage")),
            "net_profit_margin": (net_profit / revenue * 100) if revenue else _safe_float(merged.get("net_profit_margin")),
            "return_on_equity": (net_profit / equity * 100) if equity else _safe_float(merged.get("return_on_equity")),
            "return_on_assets": (net_profit / total_assets * 100) if total_assets else _safe_float(merged.get("return_on_assets")),
            "operating_cash_flow": _safe_float(merged.get("operating_cash_flow")),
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
    gst_analysis = {}
    if gst_row:
        raw_gst = gst_row.get("raw_data", {})
        gst_analysis = {
            "itc_mismatch_pct": raw_gst.get("itc_mismatch_pct"),
            "revenue_consistent": gst_row.get("revenue_consistent", True),
            "circular_trading_risk": gst_row.get("circular_trading_risk", False),
            "risk_summary": raw_gst.get("detailed_findings", "GST data loaded from DB."),
            "risk_flags": gst_row.get("risk_flags", []),
            "compliance_score": raw_gst.get("compliance_score"),
            "gstr_2a_vs_3b_analysis": raw_gst.get("gstr_2a_vs_3b_analysis"),
        }

    # Load banking analysis
    bank_row = await db.banking_analysis.find_one(
        {"company_id": company_id},
        sort=[("analyzed_at", -1)],
    )
    banking_analysis = {}
    if bank_row:
        raw_bank = bank_row.get("raw_data", {})
        banking_analysis = {
            "banking_health_score": _safe_float(bank_row.get("banking_health_score")),
            "average_bank_balance": _safe_float(bank_row.get("average_bank_balance")),
            "cheque_return_ratio": _safe_float(bank_row.get("cheque_return_ratio")),
            "circular_transactions_detected": bank_row.get("circular_transactions_detected", False),
            "risk_flags": bank_row.get("risk_flags", []),
            "detailed_findings": raw_bank.get("detailed_findings", ""),
            "cash_flow_volatility": raw_bank.get("cash_flow_volatility", "N/A"),
            "debt_servicing_capacity": raw_bank.get("debt_servicing_capacity", "N/A"),
        }

    # Load news articles
    news_cursor = db.news_articles.find({"company_id": company_id}).sort("published_at", -1)
    news_docs = await news_cursor.to_list(length=50)
    news_list = [
        {"title": n.get("title"), "sentiment": n.get("sentiment", "neutral"),
         "source": n.get("source"), "summary": n.get("summary", "")}
        for n in news_docs
    ]

    # Load litigation cases
    lit_cursor = db.litigation_cases.find({"company_id": company_id})
    lit_docs = await lit_cursor.to_list(length=50)
    litigation_list = [
        {"case_type": c.get("case_type", "N/A"), "risk_impact": c.get("risk_impact", "N/A"),
         "summary": c.get("summary", ""), "status": c.get("status", "N/A")}
        for c in lit_docs
    ]

    # Load sector/research data
    research_row = await db.research_results.find_one(
        {"company_id": company_id}, sort=[("completed_at", -1)]
    )
    if research_row and research_row.get("sector_analysis"):
        sa = research_row["sector_analysis"]
        sector_risk = {
            "sector": sa.get("sector", company_data.get("sector", "N/A")),
            "base_risk": sa.get("base_risk", "N/A"),
            "adjusted_risk": sa.get("adjusted_risk", 0.45),
            "growth_outlook": sa.get("growth_outlook", "N/A"),
            "is_cyclical": sa.get("is_cyclical", False),
            "risk_label": sa.get("risk_label", "medium"),
        }
    else:
        sector_risk = {
            "sector": company_data.get("sector", "N/A"),
            "adjusted_risk": 0.45,
            "risk_label": "medium",
        }

    # Load regulatory data from research results
    if research_row:
        mca_data = research_row.get("regulatory_analysis", {}).get("mca", {"results": [], "risk_flags": []})
        ecourts_data = research_row.get("regulatory_analysis", {}).get("ecourts", {"cases": [], "total_found": 0})
        cibil_data = research_row.get("regulatory_analysis", {}).get("cibil", {"indicators": [], "ratings_found": [], "negative_indicators": 0})
    else:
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
        "sector_risk": sector_risk,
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
