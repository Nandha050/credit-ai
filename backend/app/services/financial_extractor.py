"""Financial Data Extractor — pulls structured financial metrics from parsed documents."""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class FinancialExtractor:
    """Extract and compute financial metrics from parsed document data."""

    # Regex patterns for common financial line items (including Indian terminology)
    PATTERNS = {
        "revenue": r"(?:total\s+)?(?:revenue|income|turnover|sales|gross\s+receipts)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "cost_of_goods": r"(?:cost\s+of\s+(?:goods\s+sold|sales|revenue|materials?)|purchases?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "operating_expenses": r"(?:total\s+)?(?:operating\s+(?:expenses?|expenditure)|admin(?:istrative)?\s+expenses?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "depreciation": r"depreciation(?:\s+and\s+amortization|\s+&\s+amortisation)?\s*[:\-]?\s*([\d,]+\.?\d*)",
        "interest_expense": r"(?:interest|finance)\s+(?:expense|cost|charges?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "net_profit": r"(?:net\s+)?(?:profit|income|surplus)\s+(?:after\s+tax|for\s+the\s+(?:year|period)|PAT)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "total_assets": r"total\s+assets\s*[:\-]?\s*([\d,]+\.?\d*)",
        "current_assets": r"(?:total\s+)?current\s+assets\s*[:\-]?\s*([\d,]+\.?\d*)",
        "fixed_assets": r"(?:total\s+)?(?:fixed|non[\-\s]current|tangible)\s+assets\s*[:\-]?\s*([\d,]+\.?\d*)",
        "total_liabilities": r"total\s+liabilities\s*[:\-]?\s*([\d,]+\.?\d*)",
        "current_liabilities": r"(?:total\s+)?current\s+liabilities\s*[:\-]?\s*([\d,]+\.?\d*)",
        "long_term_debt": r"(?:long[\-\s]term\s+)?(?:borrowings?|debt|term\s+loans?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "equity": r"(?:total\s+)?(?:shareholders?['\u2019]?\s+)?(?:equity|funds?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        # Indian-specific line items
        "sundry_debtors": r"(?:sundry\s+debtors?|trade\s+receivables?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "sundry_creditors": r"(?:sundry\s+creditors?|trade\s+payables?)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "reserves_surplus": r"(?:reserves?\s+(?:and|&)\s+surplus)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "share_capital": r"(?:(?:paid[\-\s]up|authorised|authorized)\s+)?(?:share\s+)?capital\s*[:\-]?\s*([\d,]+\.?\d*)",
        "secured_loans": r"secured\s+loans?\s*[:\-]?\s*([\d,]+\.?\d*)",
        "unsecured_loans": r"unsecured\s+loans?\s*[:\-]?\s*([\d,]+\.?\d*)",
        "contingent_liabilities": r"contingent\s+liabilit(?:y|ies)\s*[:\-]?\s*([\d,]+\.?\d*)",
        "promoter_contribution": r"promoter(?:'?s?)?\s+(?:contribution|stake|holding)\s*[:\-]?\s*([\d,]+\.?\d*)",
    }

    @staticmethod
    def _parse_number(value: str) -> Optional[float]:
        """Convert extracted string to float."""
        try:
            return float(value.replace(",", ""))
        except (ValueError, AttributeError):
            return None

    async def extract_from_text(self, text: str) -> dict[str, Any]:
        """Extract financial fields using regex from raw text."""
        extracted: dict[str, Any] = {}
        text_lower = text.lower()

        for field, pattern in self.PATTERNS.items():
            match = re.search(pattern, text_lower)
            if match:
                extracted[field] = self._parse_number(match.group(1))

        return extracted

    async def extract_from_tables(self, tables: list[list[list[str]]]) -> dict[str, Any]:
        """Extract financial data from parsed table structures."""
        extracted: dict[str, Any] = {}
        for table in tables:
            if len(table) < 2:
                continue
            df = pd.DataFrame(table[1:], columns=table[0])
            # Attempt to match column headers to known fields
            for col in df.columns:
                if col is None:
                    continue
                col_lower = str(col).lower()
                for field in self.PATTERNS:
                    if field.replace("_", " ") in col_lower:
                        values = df[col].dropna().tolist()
                        if values:
                            extracted[field] = self._parse_number(str(values[-1]))
        return extracted

    @staticmethod
    def compute_ratios(data: dict[str, Any]) -> dict[str, Optional[float]]:
        """Compute standard financial ratios from extracted data."""
        ratios: dict[str, Optional[float]] = {}

        ca = data.get("current_assets")
        cl = data.get("current_liabilities")
        ratios["current_ratio"] = round(ca / cl, 4) if ca and cl and cl != 0 else None

        tl = data.get("total_liabilities")
        eq = data.get("equity")
        ratios["debt_equity_ratio"] = round(tl / eq, 4) if tl and eq and eq != 0 else None

        ebit = data.get("ebit") or data.get("net_profit")
        ie = data.get("interest_expense")
        ratios["interest_coverage"] = round(ebit / ie, 4) if ebit and ie and ie != 0 else None

        np_ = data.get("net_profit")
        rev = data.get("revenue")
        ratios["net_profit_margin"] = round(np_ / rev, 4) if np_ and rev and rev != 0 else None

        ratios["return_on_equity"] = round(np_ / eq, 4) if np_ and eq and eq != 0 else None

        ta = data.get("total_assets")
        ratios["return_on_assets"] = round(np_ / ta, 4) if np_ and ta and ta != 0 else None

        return ratios

    @staticmethod
    def detect_anomalies(records: list[dict]) -> list[dict]:
        """Flag anomalies such as revenue inflation across fiscal years."""
        anomalies: list[dict] = []
        if len(records) < 2:
            return anomalies

        df = pd.DataFrame(records).sort_values("fiscal_year")

        # Check revenue growth > 100% YoY
        if "revenue" in df.columns:
            df["rev_growth"] = df["revenue"].pct_change()
            spikes = df[df["rev_growth"] > 1.0]
            for _, row in spikes.iterrows():
                anomalies.append({
                    "type": "revenue_inflation",
                    "fiscal_year": row.get("fiscal_year"),
                    "growth_pct": round(float(row["rev_growth"]) * 100, 2),
                    "message": f"Revenue grew {round(float(row['rev_growth']) * 100, 1)}% YoY — possible inflation.",
                })

        # Check if profit margin is unusually high
        if "net_profit_margin" in df.columns:
            high_margin = df[df["net_profit_margin"] > 0.5]
            for _, row in high_margin.iterrows():
                anomalies.append({
                    "type": "high_margin",
                    "fiscal_year": row.get("fiscal_year"),
                    "margin": float(row["net_profit_margin"]),
                    "message": "Net profit margin exceeds 50% — verify accuracy.",
                })

        return anomalies
