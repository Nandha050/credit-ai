"""CAM Generator — produces Credit Appraisal Memo in Word and PDF formats."""

from __future__ import annotations

import logging
from pathlib import Path
from datetime import datetime
from typing import Any

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class CAMGenerator:
    """Generate a professional Credit Appraisal Memo (CAM) report."""

    def __init__(self):
        self.reports_dir = Path(settings.REPORTS_DIR)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def _add_heading(self, doc: Document, text: str, level: int = 1) -> None:
        heading = doc.add_heading(text, level=level)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)

    def _add_table(self, doc: Document, headers: list[str], rows: list[list[str]]) -> None:
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Light Grid Accent 1"
        for i, header in enumerate(headers):
            table.rows[0].cells[i].text = header
        for row_data in rows:
            row = table.add_row()
            for i, val in enumerate(row_data):
                row.cells[i].text = str(val)

    async def generate(self, data: dict[str, Any]) -> dict[str, str]:
        """Generate CAM report and return file paths.

        Parameters
        ----------
        data : dict containing:
            company, financials, risk_score, litigation, news,
            sector_risk, executive_summary, due_diligence_notes
        """
        company = data.get("company", {})
        company_name = company.get("name", "Unknown Company")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = company_name.replace(" ", "_")[:30]

        doc = Document()

        # ── Title Page ────────────────────────────────────
        doc.add_paragraph()
        title = doc.add_heading("CREDIT APPRAISAL MEMORANDUM", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subtitle = doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = subtitle.add_run(company_name)
        run.font.size = Pt(18)
        run.bold = True

        date_para = doc.add_paragraph()
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_para.add_run(f"Date: {datetime.now().strftime('%B %d, %Y')}").font.size = Pt(12)

        doc.add_paragraph()
        doc.add_paragraph("CONFIDENTIAL", style="Intense Quote")
        doc.add_page_break()

        # ── Table of Contents ─────────────────────────────
        self._add_heading(doc, "Table of Contents")
        toc_items = [
            "1. Executive Summary",
            "2. Company Profile",
            "3. Financial Analysis",
            "4. Industry & Sector Analysis",
            "5. Risk Assessment",
            "6. Research & Due Diligence",
            "7. Lending Recommendation",
        ]
        for item in toc_items:
            doc.add_paragraph(item, style="List Number")
        doc.add_page_break()

        # ── 1. Executive Summary ──────────────────────────
        self._add_heading(doc, "1. Executive Summary")
        doc.add_paragraph(data.get("executive_summary", "Executive summary pending."))
        doc.add_page_break()

        # ── 2. Company Profile ────────────────────────────
        self._add_heading(doc, "2. Company Profile")
        profile_fields = [
            ("Company Name", company.get("name")),
            ("CIN", company.get("cin")),
            ("PAN", company.get("pan")),
            ("Industry", company.get("industry")),
            ("Sector", company.get("sector")),
            ("Incorporation Date", company.get("incorporation_date")),
            ("Registered Address", company.get("registered_address")),
            ("Website", company.get("website")),
            ("Promoters", ", ".join(company.get("promoter_names", []))),
        ]
        self._add_table(doc, ["Field", "Details"], [[f, str(v or "N/A")] for f, v in profile_fields])
        doc.add_page_break()

        # ── 3. Financial Analysis ─────────────────────────
        self._add_heading(doc, "3. Financial Analysis")
        financials = data.get("financials", [])
        if financials:
            self._add_heading(doc, "3.1 Key Financial Metrics", level=2)
            headers = ["Metric", "Value"]
            latest = financials[-1] if isinstance(financials, list) else financials
            metrics = [
                ("Revenue", f"₹{latest.get('revenue', 'N/A'):,.2f}" if latest.get('revenue') else "N/A"),
                ("EBITDA", f"₹{latest.get('ebitda', 'N/A'):,.2f}" if latest.get('ebitda') else "N/A"),
                ("Net Profit", f"₹{latest.get('net_profit', 'N/A'):,.2f}" if latest.get('net_profit') else "N/A"),
                ("Total Assets", f"₹{latest.get('total_assets', 'N/A'):,.2f}" if latest.get('total_assets') else "N/A"),
                ("Equity", f"₹{latest.get('equity', 'N/A'):,.2f}" if latest.get('equity') else "N/A"),
            ]
            self._add_table(doc, headers, [[m, v] for m, v in metrics])

            self._add_heading(doc, "3.2 Key Ratios", level=2)
            ratios = [
                ("Current Ratio", latest.get("current_ratio")),
                ("Debt/Equity Ratio", latest.get("debt_equity_ratio")),
                ("Interest Coverage", latest.get("interest_coverage")),
                ("Net Profit Margin", latest.get("net_profit_margin")),
                ("Return on Equity", latest.get("return_on_equity")),
                ("Return on Assets", latest.get("return_on_assets")),
            ]
            self._add_table(doc, ["Ratio", "Value"], [[r, f"{v:.4f}" if v else "N/A"] for r, v in ratios])

            # Anomalies
            anomalies = latest.get("anomaly_flags", [])
            if anomalies:
                self._add_heading(doc, "3.3 Data Anomalies", level=2)
                for an in anomalies:
                    doc.add_paragraph(f"⚠ {an.get('message', str(an))}", style="List Bullet")
        else:
            doc.add_paragraph("Financial data not available.")
        doc.add_page_break()

        # ── 4. Industry Analysis ──────────────────────────
        self._add_heading(doc, "4. Industry & Sector Analysis")
        sector = data.get("sector_risk", {})
        if sector:
            sector_rows = [
                ("Sector", sector.get("sector", "N/A")),
                ("Base Risk", str(sector.get("base_risk", "N/A"))),
                ("Adjusted Risk", str(sector.get("adjusted_risk", "N/A"))),
                ("Growth Outlook", sector.get("growth_outlook", "N/A")),
                ("Cyclical", "Yes" if sector.get("is_cyclical") else "No"),
                ("Risk Label", sector.get("risk_label", "N/A")),
            ]
            self._add_table(doc, ["Parameter", "Assessment"], [[r, v] for r, v in sector_rows])
        doc.add_page_break()

        # ── 5. Risk Assessment ────────────────────────────
        self._add_heading(doc, "5. Risk Assessment")
        risk = data.get("risk_score", {})
        if risk:
            self._add_heading(doc, "5.1 Five Cs of Credit", level=2)
            five_cs = [
                ("Character", risk.get("character_score")),
                ("Capacity", risk.get("capacity_score")),
                ("Capital", risk.get("capital_score")),
                ("Collateral", risk.get("collateral_score")),
                ("Conditions", risk.get("conditions_score")),
            ]
            self._add_table(doc, ["Factor", "Score (0-100)"], [[c, f"{s:.1f}" if s else "N/A"] for c, s in five_cs])

            doc.add_paragraph()
            doc.add_paragraph(f"Overall Risk Score: {risk.get('overall_score', 'N/A')}/100")
            doc.add_paragraph(f"Risk Grade: {risk.get('risk_grade', 'N/A')}")
            doc.add_paragraph()

            self._add_heading(doc, "5.2 Risk Explanation", level=2)
            doc.add_paragraph(risk.get("explanation", "Explanation pending."))

        doc.add_page_break()

        # ── 6. Research & Due Diligence ───────────────────
        self._add_heading(doc, "6. Research & Due Diligence")

        # Litigation
        litigation = data.get("litigation", [])
        self._add_heading(doc, "6.1 Litigation Review", level=2)
        if litigation:
            lit_rows = [[
                c.get("case_type", "N/A"),
                c.get("risk_impact", "N/A"),
                (c.get("summary") or "N/A")[:80],
            ] for c in litigation[:10]]
            self._add_table(doc, ["Type", "Impact", "Summary"], lit_rows)
        else:
            doc.add_paragraph("No significant litigation found.")

        # News
        news = data.get("news", [])
        self._add_heading(doc, "6.2 News Analysis", level=2)
        if news:
            for art in news[:5]:
                doc.add_paragraph(
                    f"• {art.get('title', 'N/A')} — {art.get('sentiment', 'neutral').upper()}",
                    style="List Bullet",
                )
        else:
            doc.add_paragraph("No recent news found.")

        # Due diligence notes
        notes = data.get("due_diligence_notes", [])
        if notes:
            self._add_heading(doc, "6.3 Credit Officer Notes", level=2)
            for note in notes:
                doc.add_paragraph(f"[{note.get('category', 'general')}] {note.get('content', '')}")

        doc.add_page_break()

        # ── 7. Lending Recommendation ─────────────────────
        self._add_heading(doc, "7. Lending Recommendation")
        if risk:
            decision = risk.get("decision", "under_review").upper()
            doc.add_paragraph(f"Decision: {decision}", style="Intense Quote")
            rec_rows = [
                ("Recommended Loan Amount", f"₹{risk.get('recommended_amount', 0):,.2f}"),
                ("Suggested Interest Rate", f"{risk.get('recommended_rate', 'N/A')}%"),
                ("Suggested Tenure", f"{risk.get('recommended_tenure', 'N/A')} months"),
            ]
            self._add_table(doc, ["Parameter", "Recommendation"], [[r, v] for r, v in rec_rows])
        else:
            doc.add_paragraph("Risk scoring incomplete — recommendation pending.")

        # ── Save Word ─────────────────────────────────────
        word_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.docx"
        doc.save(str(word_path))
        logger.info(f"CAM Word report saved: {word_path}")

        # ── Save PDF (via WeasyPrint) ─────────────────────
        pdf_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.pdf"
        try:
            from weasyprint import HTML
            # Convert docx text representation to basic HTML for PDF
            html_content = self._build_html(data, company_name)
            HTML(string=html_content).write_pdf(str(pdf_path))
            logger.info(f"CAM PDF report saved: {pdf_path}")
        except ImportError:
            logger.warning("WeasyPrint not installed — PDF generation skipped.")
            pdf_path = None
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            pdf_path = None

        return {
            "word_path": str(word_path),
            "pdf_path": str(pdf_path) if pdf_path else None,
        }

    def _build_html(self, data: dict[str, Any], company_name: str) -> str:
        """Build a basic HTML version for PDF conversion."""
        risk = data.get("risk_score", {})
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  body {{ font-family: Arial, sans-serif; margin: 40px; color: #333; }}
  h1 {{ color: #1A365D; border-bottom: 2px solid #1A365D; padding-bottom: 10px; }}
  h2 {{ color: #2C5282; }}
  table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
  th, td {{ border: 1px solid #CBD5E0; padding: 8px 12px; text-align: left; }}
  th {{ background-color: #EBF4FF; }}
  .decision {{ font-size: 24px; font-weight: bold; color: #1A365D; text-align: center;
               padding: 20px; border: 2px solid #1A365D; margin: 20px 0; }}
</style></head><body>
<h1>Credit Appraisal Memorandum</h1>
<h2>{company_name}</h2>
<p><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y')}</p>
<hr>
<h2>Executive Summary</h2>
<p>{data.get('executive_summary', 'Pending')}</p>
<h2>Risk Assessment</h2>
<p>Overall Score: <strong>{risk.get('overall_score', 'N/A')}/100</strong> | Grade: <strong>{risk.get('risk_grade', 'N/A')}</strong></p>
<div class="decision">Decision: {risk.get('decision', 'UNDER REVIEW').upper()}</div>
<h2>Recommendation</h2>
<table>
<tr><th>Parameter</th><th>Value</th></tr>
<tr><td>Loan Amount</td><td>₹{risk.get('recommended_amount', 0):,.2f}</td></tr>
<tr><td>Interest Rate</td><td>{risk.get('recommended_rate', 'N/A')}%</td></tr>
<tr><td>Tenure</td><td>{risk.get('recommended_tenure', 'N/A')} months</td></tr>
</table>
</body></html>"""
