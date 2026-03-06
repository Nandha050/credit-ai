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
            "4. GST & Bank Statement Analysis",
            "5. Industry & Sector Analysis",
            "6. Risk Assessment (Five Cs of Credit)",
            "7. Research & Due Diligence",
            "8. Regulatory & Compliance Review",
            "9. Lending Recommendation",
        ]
        for item in toc_items:
            doc.add_paragraph(item, style="List Number")
        doc.add_page_break()  # page break after TOC only

        # ── 1. Executive Summary ──────────────────────────
        self._add_heading(doc, "1. Executive Summary")
        doc.add_paragraph(data.get("executive_summary", "Executive summary pending."))
        doc.add_paragraph()  # spacing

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
        doc.add_paragraph()  # spacing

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
        doc.add_paragraph()  # spacing

        # ── 4. GST & Bank Statement Analysis ──────────────
        self._add_heading(doc, "4. GST & Bank Statement Analysis")

        gst = data.get("gst_analysis", {})
        if gst:
            self._add_heading(doc, "4.1 GST Analysis", level=2)
            itc = gst.get("itc_reconciliation", {})
            if itc.get("status") == "analyzed":
                itc_rows = [
                    ("GSTR-2A ITC", f"₹{itc.get('gstr2a_itc', 0):,.0f}"),
                    ("GSTR-3B ITC Claimed", f"₹{itc.get('gstr3b_itc', 0):,.0f}"),
                    ("Difference", f"₹{itc.get('difference', 0):,.0f} ({itc.get('difference_pct', 0):.1f}%)"),
                    ("Risk Level", itc.get("risk_level", "N/A").upper()),
                ]
                self._add_table(doc, ["Parameter", "Value"], itc_rows)

            # Summary/detailed findings
            summary_text = gst.get("risk_summary", "")
            if summary_text:
                doc.add_paragraph(summary_text)

            # GST-2A vs 3B analysis
            gstr_analysis = gst.get("gstr_2a_vs_3b_analysis", "")
            if gstr_analysis:
                doc.add_paragraph(gstr_analysis)

            # Compliance score
            comp_score = gst.get("compliance_score")
            if comp_score:
                doc.add_paragraph(f"GST Compliance Score: {comp_score}/100")

            gst_flags = gst.get("risk_flags", [])
            if gst_flags:
                self._add_heading(doc, "4.2 GST Risk Flags", level=2)
                for flag in gst_flags:
                    doc.add_paragraph(f"⚠ {flag}", style="List Bullet")
        else:
            doc.add_paragraph("GST analysis not performed.")

        banking = data.get("banking_analysis", {})
        if banking and banking.get("banking_health_score"):
            self._add_heading(doc, "4.3 Bank Statement Analysis", level=2)
            bank_rows = [
                ("Banking Health Score", f"{banking.get('banking_health_score', 'N/A')}/100"),
                ("Average Bank Balance", f"₹{float(banking.get('average_bank_balance', 0) or 0):,.0f}"),
                ("Cheque Return Ratio", f"{banking.get('cheque_return_ratio', 0)}%"),
                ("Cash Flow Volatility", str(banking.get("cash_flow_volatility", "N/A"))),
                ("Debt Servicing Capacity", str(banking.get("debt_servicing_capacity", "N/A"))),
                ("Circular Transactions", "Detected" if banking.get("circular_transactions_detected") else "None"),
            ]
            self._add_table(doc, ["Metric", "Value"], bank_rows)

            findings = banking.get("detailed_findings", "")
            if findings:
                doc.add_paragraph(findings)

            bank_flags = banking.get("risk_flags", [])
            if bank_flags:
                for bf in bank_flags:
                    doc.add_paragraph(f"⚠ {bf}", style="List Bullet")
        else:
            doc.add_paragraph("Bank statement analysis not performed.")

        doc.add_paragraph()  # spacing

        # ── 5. Industry Analysis ──────────────────────────
        self._add_heading(doc, "5. Industry & Sector Analysis")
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
        doc.add_paragraph()  # spacing

        # ── 6. Risk Assessment ────────────────────────────
        self._add_heading(doc, "6. Risk Assessment (Five Cs of Credit)")
        risk = data.get("risk_score", {})
        if risk:
            self._add_heading(doc, "6.1 Five Cs of Credit", level=2)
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

            self._add_heading(doc, "6.2 Risk Explanation", level=2)
            doc.add_paragraph(risk.get("explanation", "Explanation pending."))

            # Decision explanation (explicit, transparent)
            decision_expl = risk.get("decision_explanation")
            if decision_expl:
                self._add_heading(doc, "6.3 Decision Rationale", level=2)
                doc.add_paragraph(decision_expl)

            # Loan limit methodology
            loan_method = risk.get("loan_limit_methodology")
            if loan_method:
                self._add_heading(doc, "6.4 Loan Limit Methodology", level=2)
                doc.add_paragraph(loan_method)

        doc.add_paragraph()  # spacing

        # ── 7. Research & Due Diligence ───────────────────
        self._add_heading(doc, "7. Research & Due Diligence")

        # Litigation
        litigation = data.get("litigation", [])
        self._add_heading(doc, "7.1 Litigation Review", level=2)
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
        self._add_heading(doc, "7.2 News Analysis", level=2)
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
            self._add_heading(doc, "7.3 Credit Officer Notes (Due Diligence)", level=2)
            for note in notes:
                doc.add_paragraph(
                    f"[{note.get('category', 'general').upper()}] ({note.get('author', 'Unknown')}): "
                    f"{note.get('content', '')}"
                )

        doc.add_paragraph()  # spacing

        # ── 8. Regulatory & Compliance Review ─────────────
        self._add_heading(doc, "8. Regulatory & Compliance Review")
        mca_data = data.get("mca_data", {})
        ecourts_data = data.get("ecourts_data", {})
        regulatory_data = data.get("regulatory_data", {})
        cibil_data = data.get("cibil_data", {})

        if mca_data.get("results"):
            self._add_heading(doc, "8.1 MCA Filing Review", level=2)
            mca_rows = [
                ("Charges Found", str(mca_data.get("charges_found", 0))),
                ("Director Disqualifications", str(mca_data.get("director_disqualifications", 0))),
                ("Filing Defaults", str(mca_data.get("filing_defaults", 0))),
            ]
            self._add_table(doc, ["Check", "Count"], mca_rows)
            for flag in mca_data.get("risk_flags", []):
                doc.add_paragraph(f"⚠ {flag}", style="List Bullet")
        else:
            doc.add_paragraph("MCA filing data not available.")

        if ecourts_data.get("cases"):
            self._add_heading(doc, "8.2 e-Courts / Tribunal Cases", level=2)
            doc.add_paragraph(f"Total cases found: {ecourts_data.get('total_found', 0)}")
            doc.add_paragraph(f"NCLT cases: {ecourts_data.get('nclt_cases', 0)}")
            doc.add_paragraph(f"High-impact cases: {ecourts_data.get('high_impact_cases', 0)}")
            doc.add_paragraph(ecourts_data.get("risk_summary", ""))
        else:
            doc.add_paragraph("No e-Courts/tribunal cases found.")

        if cibil_data.get("indicators"):
            self._add_heading(doc, "8.3 Credit Bureau / Rating Indicators", level=2)
            ratings = cibil_data.get("ratings_found", [])
            if ratings:
                doc.add_paragraph(f"Ratings found: {', '.join(ratings)}")
            neg = cibil_data.get("negative_indicators", 0)
            if neg > 0:
                doc.add_paragraph(f"⚠ {neg} negative credit indicator(s) found.", style="List Bullet")
            else:
                doc.add_paragraph("No adverse credit indicators found.")
        else:
            doc.add_paragraph("Credit bureau data not available.")

        doc.add_paragraph()  # spacing

        # ── 9. Lending Recommendation ─────────────────────
        self._add_heading(doc, "9. Lending Recommendation")
        if risk:
            decision = risk.get("decision", "under_review").upper()
            doc.add_paragraph(f"Decision: {decision}", style="Intense Quote")

            # Decision explanation
            decision_expl = risk.get("decision_explanation")
            if decision_expl:
                doc.add_paragraph(decision_expl)
                doc.add_paragraph()

            rec_rows = [
                ("Recommended Loan Amount", f"₹{risk.get('recommended_amount', 0):,.2f}"),
                ("Suggested Interest Rate", f"{risk.get('recommended_rate', 'N/A')}%"),
                ("Suggested Tenure", f"{risk.get('recommended_tenure', 'N/A')} months"),
            ]
            self._add_table(doc, ["Parameter", "Recommendation"], [[r, v] for r, v in rec_rows])

            # Loan limit methodology
            loan_method = risk.get("loan_limit_methodology")
            if loan_method:
                doc.add_paragraph()
                doc.add_paragraph(f"Computation basis: {loan_method}")
        else:
            doc.add_paragraph("Risk scoring incomplete — recommendation pending.")

        # ── Save Word ─────────────────────────────────────
        word_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.docx"
        doc.save(str(word_path))
        logger.info(f"CAM Word report saved: {word_path}")

        # ── Save PDF (via fpdf2) ──────────────────────────
        pdf_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.pdf"
        try:
            from fpdf import FPDF
            from fpdf.enums import XPos, YPos

            def _latin(text: str) -> str:
                return str(text).encode("latin-1", "replace").decode("latin-1")

            col1 = 50

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=20)
            pdf.add_page()

            def _nl():
                """Move cursor to next line at left margin."""
                pdf.set_x(pdf.l_margin)

            def _row(label: str, value: str):
                """Render a two-column bordered row."""
                _nl()
                pdf.cell(col1, 6, _latin(label), border=1, new_x=XPos.RIGHT)
                pdf.cell(pdf.epw - col1, 6, _latin(value), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

            def _heading(text: str):
                pdf.set_font("Helvetica", "B", 13)
                _nl()
                pdf.cell(pdf.epw, 9, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)

            def _paragraph(text: str):
                _nl()
                pdf.multi_cell(pdf.epw, 5, _latin(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

            # Title
            pdf.set_font("Helvetica", "B", 18)
            pdf.cell(pdf.epw, 12, "CREDIT APPRAISAL MEMORANDUM", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "B", 14)
            pdf.cell(pdf.epw, 10, _latin(company_name), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            pdf.cell(pdf.epw, 7, f"Date: {datetime.now().strftime('%B %d, %Y')}", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.cell(pdf.epw, 7, "CONFIDENTIAL", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(8)

            # Executive Summary
            _heading("1. Executive Summary")
            summary = data.get("executive_summary", "Pending")
            for line in summary.split("\n"):
                _paragraph(line)
            pdf.ln(4)

            # Company Profile
            _heading("2. Company Profile")
            for field, val in [
                ("Name", company.get("name")),
                ("CIN", company.get("cin")),
                ("Industry", company.get("industry")),
                ("Sector", company.get("sector")),
                ("Promoters", ", ".join(company.get("promoter_names", []))),
            ]:
                _row(field, val or "N/A")
            pdf.ln(4)

            # Financial highlights
            financials = data.get("financials", [])
            if financials:
                latest = financials[-1] if isinstance(financials, list) else financials
                _heading("3. Financial Analysis")

                pdf.set_font("Helvetica", "B", 10)
                _nl()
                pdf.cell(pdf.epw, 7, "3.1 Key Financial Metrics", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)
                for label, key in [("Revenue", "revenue"), ("EBITDA", "ebitda"),
                                   ("Net Profit", "net_profit"), ("Total Assets", "total_assets"),
                                   ("Equity", "equity")]:
                    v = latest.get(key, 0)
                    _row(label, f"INR {v:,.2f}" if isinstance(v, (int, float)) else str(v))
                pdf.ln(2)

                pdf.set_font("Helvetica", "B", 10)
                _nl()
                pdf.cell(pdf.epw, 7, "3.2 Key Ratios", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)
                for label, key in [("Current Ratio", "current_ratio"), ("Debt/Equity Ratio", "debt_equity_ratio"),
                                   ("Interest Coverage", "interest_coverage"), ("Net Profit Margin", "net_profit_margin"),
                                   ("Return on Equity", "return_on_equity"), ("Return on Assets", "return_on_assets")]:
                    v = latest.get(key)
                    _row(label, f"{v:.4f}" if v else "N/A")
                pdf.ln(4)

            # GST & Bank Statement Analysis
            _heading("4. GST & Bank Statement Analysis")
            gst = data.get("gst_analysis", {})
            if gst and gst.get("risk_summary"):
                _paragraph(str(gst.get("risk_summary", "")))
                _row("ITC Mismatch %", str(gst.get("itc_mismatch_pct", "N/A")))
                _row("Revenue Consistent", "Yes" if gst.get("revenue_consistent") else "No")
                _row("Circular Trading Risk", "Yes" if gst.get("circular_trading_risk") else "No")
            else:
                _paragraph("GST analysis not performed.")

            banking = data.get("banking_analysis", {})
            if banking and banking.get("banking_health_score"):
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 10)
                _nl()
                pdf.cell(pdf.epw, 7, "Bank Statement Analysis", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)
                _row("Banking Health Score", f"{banking.get('banking_health_score', 'N/A')}/100")
                _row("Average Bank Balance", f"INR {float(banking.get('average_bank_balance', 0) or 0):,.0f}")
                _row("Cheque Return Ratio", str(banking.get("cheque_return_ratio", "N/A")))
                _row("Circular Transactions", "Yes" if banking.get("circular_transactions_detected") else "No")
            else:
                _paragraph("Bank statement analysis not performed.")
            pdf.ln(4)

            # Industry & Sector Analysis
            _heading("5. Industry & Sector Analysis")
            sector = data.get("sector_risk", {})
            if sector:
                _row("Sector", str(sector.get("sector", "N/A")))
                _row("Base Risk", str(sector.get("base_risk", "N/A")))
                _row("Adjusted Risk", str(sector.get("adjusted_risk", "N/A")))
                _row("Growth Outlook", str(sector.get("growth_outlook", "N/A")))
                _row("Cyclical", "Yes" if sector.get("is_cyclical") else "No")
                _row("Risk Label", str(sector.get("risk_label", "N/A")))
            pdf.ln(4)

            # Risk Assessment
            risk = data.get("risk_score", {})
            if risk:
                _heading("6. Risk Assessment (Five Cs)")
                _nl()
                pdf.cell(pdf.epw, 6, f"Overall Score: {risk.get('overall_score', 'N/A')}/100  |  Grade: {risk.get('risk_grade', 'N/A')}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.cell(pdf.epw, 6, f"Decision: {str(risk.get('decision', 'N/A')).upper()}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.ln(2)

                for label, key in [("Character", "character_score"), ("Capacity", "capacity_score"),
                                   ("Capital", "capital_score"), ("Collateral", "collateral_score"),
                                   ("Conditions", "conditions_score")]:
                    _row(label, str(risk.get(key, "N/A")))
                pdf.ln(3)

                expl = risk.get("explanation", "")
                if expl:
                    pdf.set_font("Helvetica", "B", 11)
                    _nl()
                    pdf.cell(pdf.epw, 7, "Risk Explanation", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                    pdf.set_font("Helvetica", "", 9)
                    for line in expl.split("\n"):
                        _paragraph(line)

            pdf.ln(4)

            # Research & Due Diligence
            _heading("7. Research & Due Diligence")
            litigation = data.get("litigation", [])
            pdf.set_font("Helvetica", "B", 10)
            _nl()
            pdf.cell(pdf.epw, 7, "7.1 Litigation Review", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 9)
            if litigation:
                for c in litigation[:10]:
                    _row(
                        str(c.get("case_type", "N/A")),
                        _latin((c.get("summary") or "N/A")[:80]),
                    )
            else:
                _paragraph("No significant litigation found.")
            pdf.ln(2)

            news = data.get("news", [])
            pdf.set_font("Helvetica", "B", 10)
            _nl()
            pdf.cell(pdf.epw, 7, "7.2 News Analysis", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 9)
            if news:
                for art in news[:5]:
                    _paragraph(f"* {art.get('title', 'N/A')} -- {str(art.get('sentiment', 'neutral')).upper()}")
            else:
                _paragraph("No recent news found.")

            dd_notes = data.get("due_diligence_notes", [])
            if dd_notes:
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 10)
                _nl()
                pdf.cell(pdf.epw, 7, "7.3 Credit Officer Notes", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)
                for note in dd_notes:
                    _paragraph(
                        f"[{str(note.get('category', 'general')).upper()}] ({note.get('author', 'Unknown')}): "
                        f"{note.get('content', '')}"
                    )
            pdf.ln(4)

            # Regulatory & Compliance
            _heading("8. Regulatory & Compliance Review")
            mca_data = data.get("mca_data", {})
            ecourts_data = data.get("ecourts_data", {})
            cibil_data = data.get("cibil_data", {})
            if mca_data.get("results"):
                _paragraph("MCA filing data available.")
                for flag in mca_data.get("risk_flags", []):
                    _paragraph(f"! {flag}")
            else:
                _paragraph("MCA filing data not available.")
            if ecourts_data.get("cases"):
                _paragraph(f"e-Courts cases found: {ecourts_data.get('total_found', 0)}")
            else:
                _paragraph("No e-Courts/tribunal cases found.")
            if cibil_data.get("indicators"):
                ratings = cibil_data.get("ratings_found", [])
                if ratings:
                    _paragraph(f"Ratings: {', '.join(str(r) for r in ratings)}")
            else:
                _paragraph("Credit bureau data not available.")

            pdf.ln(4)

            # Recommendation
            pdf.add_page()
            _heading("9. Lending Recommendation")
            if risk:
                dec_expl = risk.get("decision_explanation", "")
                if dec_expl:
                    _paragraph(dec_expl)
                    pdf.ln(3)
                _row("Loan Amount", f"INR {risk.get('recommended_amount', 0):,.2f}")
                _row("Interest Rate", f"{risk.get('recommended_rate', 'N/A')}%")
                _row("Tenure", f"{risk.get('recommended_tenure', 'N/A')} months")

            pdf.output(str(pdf_path))
            logger.info(f"CAM PDF report saved: {pdf_path}")
        except ImportError:
            logger.warning("fpdf2 not installed — PDF generation skipped.")
            pdf_path = None
        except Exception as e:
            import traceback
            logger.error(f"PDF generation failed: {e}\n{traceback.format_exc()}")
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
<h2>1. Executive Summary</h2>
<p>{data.get('executive_summary', 'Pending')}</p>

<h2>6. Risk Assessment (Five Cs of Credit)</h2>
<p>Overall Score: <strong>{risk.get('overall_score', 'N/A')}/100</strong> | Grade: <strong>{risk.get('risk_grade', 'N/A')}</strong></p>
<div class="decision">Decision: {risk.get('decision', 'UNDER REVIEW').upper()}</div>
<p>{risk.get('decision_explanation', '')}</p>

<h2>8. Regulatory & Compliance Review</h2>
<p>GST Risk: {data.get('gst_analysis', {{}}).get('risk_summary', 'Not assessed')}</p>
<p>Banking Health Score: {data.get('banking_analysis', {{}}).get('banking_health_score', 'N/A')}</p>

<h2>9. Lending Recommendation</h2>
<table>
<tr><th>Parameter</th><th>Value</th></tr>
<tr><td>Loan Amount</td><td>₹{risk.get('recommended_amount', 0):,.2f}</td></tr>
<tr><td>Interest Rate</td><td>{risk.get('recommended_rate', 'N/A')}%</td></tr>
<tr><td>Tenure</td><td>{risk.get('recommended_tenure', 'N/A')} months</td></tr>
</table>
<p><em>{risk.get('loan_limit_methodology', '')}</em></p>
</body></html>"""
