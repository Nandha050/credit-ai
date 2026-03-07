"""CAM Generator — produces Credit Appraisal Memo in Word (.docx) and PDF formats.

Generates a detailed, professional CAM report matching the Intelli-Credit
hackathon specification with 9 sections:
  1. Executive Summary
  2. Company Profile
  3. Financial Analysis
  4. GST & Bank Statement Analysis
  5. Industry & Sector Analysis
  6. Risk Assessment (Five Cs of Credit)
  7. Research & Due Diligence
  8. Regulatory & Compliance Review
  9. Lending Recommendation
"""

from __future__ import annotations

import logging
from pathlib import Path
from datetime import datetime
from typing import Any

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

NAVY = RGBColor(0x1A, 0x36, 0x5D)
DARK = RGBColor(0x33, 0x33, 0x33)


def _fmt_inr(val, prefix: str = "INR ") -> str:
    """Format a numeric value as INR currency string."""
    if val is None or val == 0:
        return "N/A"
    if isinstance(val, str):
        try:
            val = float(str(val).replace(",", "").replace("\u20b9", "").strip())
        except (ValueError, TypeError):
            return str(val)
    return f"{prefix}{val:,.2f}"


def _fmt_ratio(val) -> str:
    """Format a ratio value."""
    if val is None or val == 0:
        return "N/A"
    if isinstance(val, (int, float)):
        return f"{val:.4f}"
    return str(val)


class CAMGenerator:
    """Generate a professional Credit Appraisal Memo (CAM) report."""

    def __init__(self):
        self.reports_dir = Path(settings.REPORTS_DIR)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    # ── DOCX Helpers ──────────────────────────────────────

    @staticmethod
    def _set_cell_font(cell, size: int = 9, bold: bool = False):
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(size)
                run.font.bold = bold

    def _add_heading(self, doc: Document, text: str, level: int = 1) -> None:
        heading = doc.add_heading(text, level=level)
        for run in heading.runs:
            run.font.color.rgb = NAVY

    def _add_key_value_table(self, doc: Document, rows: list[tuple[str, str]]) -> None:
        table = doc.add_table(rows=len(rows), cols=2)
        table.style = "Light Grid Accent 1"
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        for i, (label, value) in enumerate(rows):
            table.rows[i].cells[0].text = str(label)
            table.rows[i].cells[1].text = str(value)
            self._set_cell_font(table.rows[i].cells[0], bold=True)
            self._set_cell_font(table.rows[i].cells[1])

    def _add_data_table(self, doc: Document, headers: list[str], rows: list[list[str]]) -> None:
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = "Light Grid Accent 1"
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        for i, h in enumerate(headers):
            table.rows[0].cells[i].text = h
            self._set_cell_font(table.rows[0].cells[i], bold=True)
        for r_idx, row_data in enumerate(rows):
            for c_idx, val in enumerate(row_data):
                table.rows[r_idx + 1].cells[c_idx].text = str(val)
                self._set_cell_font(table.rows[r_idx + 1].cells[c_idx])

    def _add_paragraph(self, doc: Document, text: str, bold: bool = False,
                       size: int = 10, space_after: int = 4) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.space_before = Pt(0)
        run = p.add_run(str(text))
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = DARK

    # ── Main Generate ─────────────────────────────────────

    async def generate(self, data: dict[str, Any]) -> dict[str, str]:
        company = data.get("company", {})
        company_name = company.get("name", "Unknown Company")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = company_name.replace(" ", "_")[:30]

        doc = Document()

        # Reduce default paragraph spacing globally
        style = doc.styles["Normal"]
        style.font.size = Pt(10)
        style.paragraph_format.space_after = Pt(2)
        style.paragraph_format.space_before = Pt(0)

        # ── Title Page ────────────────────────────────────
        for _ in range(3):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)

        title = doc.add_heading("CREDIT APPRAISAL MEMORANDUM", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            run.font.color.rgb = NAVY
            run.font.size = Pt(26)

        subtitle = doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = subtitle.add_run(company_name)
        r.font.size = Pt(20)
        r.bold = True
        r.font.color.rgb = NAVY

        date_p = doc.add_paragraph()
        date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = date_p.add_run(f"Date: {datetime.now().strftime('%B %d, %Y')}")
        r2.font.size = Pt(12)

        conf = doc.add_paragraph()
        conf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r3 = conf.add_run("CONFIDENTIAL")
        r3.font.size = Pt(14)
        r3.bold = True
        r3.font.color.rgb = RGBColor(0xCC, 0x00, 0x00)

        doc.add_page_break()

        # Get data references
        financials_list = data.get("financials", [])
        latest = (
            financials_list[-1]
            if isinstance(financials_list, list) and financials_list
            else (financials_list if isinstance(financials_list, dict) else {})
        )
        risk = data.get("risk_score", {})
        gst = data.get("gst_analysis", {})
        banking = data.get("banking_analysis", {})
        sector = data.get("sector_risk", {})
        litigation = data.get("litigation", [])
        news = data.get("news", [])
        dd_notes = data.get("due_diligence_notes", [])
        mca_data = data.get("mca_data", {})
        ecourts_data = data.get("ecourts_data", {})
        cibil_data = data.get("cibil_data", {})

        # ── 1. Executive Summary ──────────────────────────
        self._add_heading(doc, "1. Executive Summary")
        summary_text = data.get("executive_summary", "Executive summary pending.")
        for para in summary_text.split("\n"):
            para = para.strip()
            if para:
                clean = para.replace("**", "").replace("##", "").strip()
                is_bold = para.startswith("**") or para.startswith("##")
                self._add_paragraph(doc, clean, bold=is_bold, size=10)

        # ── 2. Company Profile ────────────────────────────
        self._add_heading(doc, "2. Company Profile")
        self._add_key_value_table(doc, [
            ("Name", company.get("name", "N/A")),
            ("CIN", company.get("cin", "N/A")),
            ("Industry", company.get("industry", "N/A")),
            ("Sector", company.get("sector", "N/A")),
            ("Promoters", ", ".join(company.get("promoter_names", [])) or "N/A"),
        ])

        # ── 3. Financial Analysis ─────────────────────────
        self._add_heading(doc, "3. Financial Analysis")

        if latest:
            self._add_heading(doc, "3.1 Key Financial Metrics", level=2)
            self._add_key_value_table(doc, [
                ("Revenue", _fmt_inr(latest.get("revenue"))),
                ("EBITDA", _fmt_inr(latest.get("ebitda"))),
                ("Net Profit", _fmt_inr(latest.get("net_profit"))),
                ("Total Assets", _fmt_inr(latest.get("total_assets"))),
                ("Equity", _fmt_inr(latest.get("equity"))),
            ])

            self._add_heading(doc, "3.2 Key Ratios", level=2)
            self._add_key_value_table(doc, [
                ("Current Ratio", _fmt_ratio(latest.get("current_ratio"))),
                ("Debt/Equity Ratio", _fmt_ratio(latest.get("debt_equity_ratio"))),
                ("Interest Coverage", _fmt_ratio(latest.get("interest_coverage"))),
                ("Net Profit Margin", _fmt_ratio(latest.get("net_profit_margin"))),
                ("Return on Equity", _fmt_ratio(latest.get("return_on_equity"))),
                ("Return on Assets", _fmt_ratio(latest.get("return_on_assets"))),
            ])
        else:
            self._add_paragraph(doc, "Financial data not available.")

        # ── 4. GST & Bank Statement Analysis ──────────────
        self._add_heading(doc, "4. GST & Bank Statement Analysis")

        risk_summary = gst.get("risk_summary", "")
        if risk_summary:
            self._add_paragraph(doc, risk_summary, size=10)

        self._add_key_value_table(doc, [
            ("ITC Mismatch %",
             str(gst.get("itc_mismatch_pct")) if gst.get("itc_mismatch_pct") else "None"),
            ("Revenue Consistent", "Yes" if gst.get("revenue_consistent") else "No"),
            ("Circular Trading Risk", "Yes" if gst.get("circular_trading_risk") else "No"),
        ])

        gst_flags = gst.get("risk_flags", [])
        if gst_flags:
            self._add_heading(doc, "GST Risk Flags", level=3)
            for flag in gst_flags:
                doc.add_paragraph(f"  {flag}", style="List Bullet")

        self._add_heading(doc, "Bank Statement Analysis", level=2)
        self._add_key_value_table(doc, [
            ("Banking Health Score",
             f"{banking.get('banking_health_score', 'N/A')}/100"
             if banking.get("banking_health_score") else "N/A"),
            ("Average Bank Balance", _fmt_inr(banking.get("average_bank_balance"))),
            ("Cheque Return Ratio", str(banking.get("cheque_return_ratio", "N/A"))),
            ("Circular Transactions",
             "Yes" if banking.get("circular_transactions_detected") else "No"),
        ])

        # ── 5. Industry & Sector Analysis ─────────────────
        self._add_heading(doc, "5. Industry & Sector Analysis")
        self._add_key_value_table(doc, [
            ("Sector", sector.get("sector", "N/A")),
            ("Base Risk", str(sector.get("base_risk", "N/A"))),
            ("Adjusted Risk", str(sector.get("adjusted_risk", "N/A"))),
            ("Growth Outlook", sector.get("growth_outlook", "N/A")),
            ("Cyclical", "Yes" if sector.get("is_cyclical") else "No"),
            ("Risk Label", sector.get("risk_label", "N/A")),
        ])

        # ── 6. Risk Assessment ────────────────────────────
        self._add_heading(doc, "6. Risk Assessment (Five Cs)")

        overall_score = risk.get("overall_score", "N/A")
        grade = risk.get("risk_grade", "N/A")
        decision = risk.get("decision", "under_review")

        self._add_paragraph(
            doc,
            f"Overall Score: {overall_score}/100  |  Grade: {grade}",
            bold=True, size=12, space_after=2,
        )
        self._add_paragraph(
            doc,
            f"Decision: {str(decision).upper()}",
            bold=True, size=12, space_after=6,
        )

        self._add_key_value_table(doc, [
            ("Character", str(risk.get("character_score", "N/A"))),
            ("Capacity", str(risk.get("capacity_score", "N/A"))),
            ("Capital", str(risk.get("capital_score", "N/A"))),
            ("Collateral", str(risk.get("collateral_score", "N/A"))),
            ("Conditions", str(risk.get("conditions_score", "N/A"))),
        ])

        # Risk Explanation
        explanation = risk.get("explanation", "")
        if explanation:
            self._add_heading(doc, "Risk Explanation", level=2)
            for line in explanation.split("\n"):
                line = line.strip()
                if line:
                    clean = line.replace("**", "").replace("##", "").strip()
                    is_bold = line.startswith("**") or line.startswith("##")
                    self._add_paragraph(doc, clean, bold=is_bold, size=10)

        # Decision rationale
        decision_expl = risk.get("decision_explanation", "")
        if decision_expl:
            self._add_heading(doc, "Decision Rationale", level=2)
            self._add_paragraph(doc, decision_expl, size=10)

        # Loan limit methodology
        loan_method = risk.get("loan_limit_methodology", "")
        if loan_method:
            self._add_heading(doc, "Loan Limit Methodology", level=2)
            self._add_paragraph(doc, loan_method, size=10)

        # ── 7. Research & Due Diligence ───────────────────
        self._add_heading(doc, "7. Research & Due Diligence")

        # 7.1 Litigation
        self._add_heading(doc, "7.1 Litigation Review", level=2)
        if litigation:
            self._add_data_table(
                doc,
                ["Type", "Summary"],
                [
                    [c.get("case_type", "N/A"), (c.get("summary") or "N/A")[:120]]
                    for c in litigation[:15]
                ],
            )
        else:
            self._add_paragraph(doc, "No significant litigation found.")

        # 7.2 News
        self._add_heading(doc, "7.2 News Analysis", level=2)
        if news:
            for art in news[:10]:
                sentiment = (art.get("sentiment") or "neutral").upper()
                title_text = art.get("title", "N/A")
                doc.add_paragraph(
                    f"* {title_text} -- {sentiment}",
                    style="List Bullet",
                )
        else:
            self._add_paragraph(doc, "No recent news found.")

        # 7.3 Due Diligence Notes
        if dd_notes:
            self._add_heading(doc, "7.3 Credit Officer Notes", level=2)
            for note in dd_notes:
                cat = (note.get("category") or "general").upper()
                author = note.get("author") or "Credit Officer"
                content = note.get("content") or ""
                self._add_paragraph(doc, f"[{cat}] ({author}): {content}", size=10)

        # ── 8. Regulatory & Compliance Review ─────────────
        self._add_heading(doc, "8. Regulatory & Compliance Review")

        if mca_data and mca_data.get("results"):
            self._add_heading(doc, "8.1 MCA Filing Review", level=2)
            for flag in mca_data.get("risk_flags", []):
                doc.add_paragraph(f"  {flag}", style="List Bullet")
        else:
            self._add_paragraph(doc, "MCA filing data not available.")

        if ecourts_data and ecourts_data.get("cases"):
            self._add_heading(doc, "8.2 e-Courts / Tribunal Cases", level=2)
            self._add_paragraph(doc, f"Total cases found: {ecourts_data.get('total_found', 0)}")
        else:
            self._add_paragraph(doc, "No e-Courts/tribunal cases found.")

        if cibil_data and cibil_data.get("indicators"):
            self._add_heading(doc, "8.3 Credit Bureau Indicators", level=2)
            ratings = cibil_data.get("ratings_found", [])
            if ratings:
                self._add_paragraph(doc, f"Ratings: {', '.join(ratings)}")
        else:
            self._add_paragraph(doc, "Credit bureau data not available.")

        # ── 9. Lending Recommendation ─────────────────────
        self._add_heading(doc, "9. Lending Recommendation")

        if decision_expl:
            self._add_paragraph(doc, decision_expl, size=10, space_after=8)

        self._add_key_value_table(doc, [
            ("Loan Amount", _fmt_inr(risk.get("recommended_amount"))),
            ("Interest Rate", f"{risk.get('recommended_rate', 'N/A')}%"),
            ("Tenure", f"{risk.get('recommended_tenure', 'N/A')} months"),
        ])

        if loan_method:
            self._add_paragraph(doc, f"Basis: {loan_method}", size=9, space_after=4)

        # ── Save Word ─────────────────────────────────────
        word_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.docx"
        doc.save(str(word_path))
        logger.info("CAM Word report saved: %s", word_path)

        # ── Save PDF ──────────────────────────────────────
        pdf_path = self._generate_pdf(
            data, company_name, safe_name, timestamp,
            latest, risk, gst, banking, sector,
            litigation, news, dd_notes,
            mca_data, ecourts_data, cibil_data,
        )

        return {
            "word_path": str(word_path),
            "pdf_path": str(pdf_path) if pdf_path else None,
        }

    # ── PDF Generation ────────────────────────────────────

    def _generate_pdf(
        self, data, company_name, safe_name, timestamp,
        latest, risk, gst, banking, sector,
        litigation, news, dd_notes,
        mca_data, ecourts_data, cibil_data,
    ) -> Path | None:
        pdf_path = self.reports_dir / f"CAM_{safe_name}_{timestamp}.pdf"
        try:
            from fpdf import FPDF
            from fpdf.enums import XPos, YPos

            def _latin(text: str) -> str:
                return str(text).encode("latin-1", "replace").decode("latin-1")

            COL1 = 55

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.set_margins(15, 15, 15)

            # ── helpers ───────────────────────────────────

            def _heading(text: str, size: int = 13):
                pdf.ln(3)
                pdf.set_font("Helvetica", "B", size)
                pdf.cell(pdf.epw, 8, _latin(text),
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)

            def _subheading(text: str):
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 11)
                pdf.cell(pdf.epw, 7, _latin(text),
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
                pdf.set_font("Helvetica", "", 9)

            def _row(label: str, value: str):
                pdf.set_x(pdf.l_margin)
                pdf.set_font("Helvetica", "B", 9)
                pdf.cell(COL1, 6, _latin(label), border=1,
                         new_x=XPos.RIGHT)
                pdf.set_font("Helvetica", "", 9)
                pdf.cell(pdf.epw - COL1, 6, _latin(value), border=1,
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)

            def _paragraph(text: str):
                pdf.set_x(pdf.l_margin)
                pdf.set_font("Helvetica", "", 9)
                pdf.multi_cell(pdf.epw, 4.5, _latin(text),
                               new_x=XPos.LMARGIN, new_y=YPos.NEXT)

            def _bullet(text: str):
                pdf.set_x(pdf.l_margin + 4)
                pdf.set_font("Helvetica", "", 9)
                pdf.multi_cell(pdf.epw - 4, 4.5, _latin(f"* {text}"),
                               new_x=XPos.LMARGIN, new_y=YPos.NEXT)

            # ── Title Page ────────────────────────────────
            pdf.add_page()
            pdf.ln(30)
            pdf.set_font("Helvetica", "B", 22)
            pdf.cell(pdf.epw, 14, "CREDIT APPRAISAL MEMORANDUM", align="C",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(pdf.epw, 12, _latin(company_name), align="C",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 11)
            pdf.cell(pdf.epw, 8,
                     f"Date: {datetime.now().strftime('%B %d, %Y')}", align="C",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(4)
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(180, 0, 0)
            pdf.cell(pdf.epw, 8, "CONFIDENTIAL", align="C",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_text_color(0, 0, 0)

            # ── 1. Executive Summary ──────────────────────
            pdf.add_page()
            _heading("1. Executive Summary")
            summary = data.get("executive_summary", "Pending")
            for line in summary.split("\n"):
                line = line.strip()
                if line:
                    clean = line.replace("**", "").replace("##", "").strip()
                    _paragraph(clean)
            pdf.ln(2)

            # ── 2. Company Profile ────────────────────────
            _heading("2. Company Profile")
            company = data.get("company", {})
            for label, val in [
                ("Name", company.get("name")),
                ("CIN", company.get("cin")),
                ("Industry", company.get("industry")),
                ("Sector", company.get("sector")),
                ("Promoters", ", ".join(company.get("promoter_names", []))),
            ]:
                _row(label, val or "N/A")
            pdf.ln(3)

            # ── 3. Financial Analysis ─────────────────────
            _heading("3. Financial Analysis")
            if latest:
                _subheading("3.1 Key Financial Metrics")
                for label, key in [
                    ("Revenue", "revenue"), ("EBITDA", "ebitda"),
                    ("Net Profit", "net_profit"),
                    ("Total Assets", "total_assets"),
                    ("Equity", "equity"),
                ]:
                    _row(label, _fmt_inr(latest.get(key)))
                pdf.ln(2)

                _subheading("3.2 Key Ratios")
                for label, key in [
                    ("Current Ratio", "current_ratio"),
                    ("Debt/Equity Ratio", "debt_equity_ratio"),
                    ("Interest Coverage", "interest_coverage"),
                    ("Net Profit Margin", "net_profit_margin"),
                    ("Return on Equity", "return_on_equity"),
                    ("Return on Assets", "return_on_assets"),
                ]:
                    _row(label, _fmt_ratio(latest.get(key)))
                pdf.ln(2)

            # ── 4. GST & Bank Statement ───────────────────
            _heading("4. GST & Bank Statement Analysis")
            risk_summary_text = gst.get("risk_summary", "")
            if risk_summary_text:
                _paragraph(risk_summary_text)
                pdf.ln(1)

            _row("ITC Mismatch %",
                 str(gst.get("itc_mismatch_pct"))
                 if gst.get("itc_mismatch_pct") else "None")
            _row("Revenue Consistent",
                 "Yes" if gst.get("revenue_consistent") else "No")
            _row("Circular Trading Risk",
                 "Yes" if gst.get("circular_trading_risk") else "No")
            pdf.ln(2)

            _subheading("Bank Statement Analysis")
            _row("Banking Health Score",
                 f"{banking.get('banking_health_score', 'N/A')}/100"
                 if banking.get("banking_health_score") else "N/A")
            _row("Average Bank Balance",
                 _fmt_inr(banking.get("average_bank_balance")))
            _row("Cheque Return Ratio",
                 str(banking.get("cheque_return_ratio", "N/A")))
            _row("Circular Transactions",
                 "Yes" if banking.get("circular_transactions_detected") else "No")
            pdf.ln(2)

            # ── 5. Industry & Sector ──────────────────────
            _heading("5. Industry & Sector Analysis")
            for label, val in [
                ("Sector", sector.get("sector", "N/A")),
                ("Base Risk", str(sector.get("base_risk", "N/A"))),
                ("Adjusted Risk", str(sector.get("adjusted_risk", "N/A"))),
                ("Growth Outlook", sector.get("growth_outlook", "N/A")),
                ("Cyclical", "Yes" if sector.get("is_cyclical") else "No"),
                ("Risk Label", sector.get("risk_label", "N/A")),
            ]:
                _row(label, val)
            pdf.ln(2)

            # ── 6. Risk Assessment ────────────────────────
            _heading("6. Risk Assessment (Five Cs)")
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_x(pdf.l_margin)
            overall_str = (
                f"Overall Score: {risk.get('overall_score', 'N/A')}/100"
                f"  |  Grade: {risk.get('risk_grade', 'N/A')}"
            )
            pdf.cell(pdf.epw, 7, _latin(overall_str),
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.cell(pdf.epw, 7,
                     f"Decision: {str(risk.get('decision', 'N/A')).upper()}",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 9)
            pdf.ln(2)

            for label, key in [
                ("Character", "character_score"),
                ("Capacity", "capacity_score"),
                ("Capital", "capital_score"),
                ("Collateral", "collateral_score"),
                ("Conditions", "conditions_score"),
            ]:
                _row(label, str(risk.get(key, "N/A")))
            pdf.ln(2)

            # Risk Explanation
            expl = risk.get("explanation", "")
            if expl:
                _subheading("Risk Explanation")
                for line in expl.split("\n"):
                    line = line.strip()
                    if line:
                        _paragraph(line.replace("**", "").replace("##", ""))

            # ── 7. Research & Due Diligence ────────────────
            _heading("7. Research & Due Diligence")

            _subheading("7.1 Litigation Review")
            if litigation:
                for c in litigation[:15]:
                    ct = c.get("case_type", "N/A")
                    sm = (c.get("summary") or "N/A")[:120]
                    _row(ct, sm)
            else:
                _paragraph("No significant litigation found.")
            pdf.ln(2)

            _subheading("7.2 News Analysis")
            if news:
                for art in news[:10]:
                    sentiment = (art.get("sentiment") or "neutral").upper()
                    title_text = art.get("title", "N/A")
                    _bullet(f"{title_text} -- {sentiment}")
            else:
                _paragraph("No recent news found.")
            pdf.ln(2)

            if dd_notes:
                _subheading("7.3 Credit Officer Notes")
                for note in dd_notes:
                    cat = (note.get("category") or "general").upper()
                    author = note.get("author") or "Credit Officer"
                    content = note.get("content") or ""
                    _paragraph(f"[{cat}] ({author}): {content}")
                pdf.ln(2)

            # ── 8. Regulatory & Compliance ────────────────
            _heading("8. Regulatory & Compliance Review")
            if mca_data and mca_data.get("results"):
                for flag in mca_data.get("risk_flags", []):
                    _bullet(flag)
            else:
                _paragraph("MCA filing data not available.")

            if ecourts_data and ecourts_data.get("cases"):
                _paragraph(
                    f"e-Courts cases found: {ecourts_data.get('total_found', 0)}"
                )
            else:
                _paragraph("No e-Courts/tribunal cases found.")

            if cibil_data and cibil_data.get("indicators"):
                ratings = cibil_data.get("ratings_found", [])
                _paragraph(
                    f"Credit ratings: {', '.join(ratings)}"
                    if ratings
                    else "No ratings."
                )
            else:
                _paragraph("Credit bureau data not available.")
            pdf.ln(2)

            # ── 9. Lending Recommendation ─────────────────
            _heading("9. Lending Recommendation")
            dec_expl = risk.get("decision_explanation", "")
            if dec_expl:
                _paragraph(dec_expl)
                pdf.ln(2)

            _row("Loan Amount", _fmt_inr(risk.get("recommended_amount")))
            _row("Interest Rate", f"{risk.get('recommended_rate', 'N/A')}%")
            _row("Tenure", f"{risk.get('recommended_tenure', 'N/A')} months")

            loan_method_text = risk.get("loan_limit_methodology", "")
            if loan_method_text:
                pdf.ln(2)
                _paragraph(f"Basis: {loan_method_text}")

            pdf.output(str(pdf_path))
            logger.info("CAM PDF report saved: %s", pdf_path)

        except ImportError:
            logger.warning("fpdf2 not installed — PDF generation skipped.")
            pdf_path = None
        except Exception as e:
            import traceback
            logger.error("PDF generation failed: %s\n%s", e, traceback.format_exc())
            pdf_path = None

        return pdf_path
