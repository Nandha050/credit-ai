"""GST Analyzer — GSTR-2A vs GSTR-3B reconciliation & circular trading detection.

This is a critical Indian-context module. It cross-references GST return data
(extracted from uploaded documents) to identify:
  1. Mismatches between GSTR-2A (auto-populated inward supplies) and GSTR-3B (self-declared)
  2. Circular trading patterns (same entities appearing as buyer AND supplier)
  3. Revenue inflation signals (GSTR-1 outward supplies vs books revenue)
  4. ITC (Input Tax Credit) discrepancies
"""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

logger = logging.getLogger(__name__)


class GSTAnalyzer:
    """Analyze GST returns for fraud indicators and reconciliation gaps."""

    # ── Extraction Patterns ───────────────────────────────
    GST_PATTERNS = {
        "gstin": r"(?:GSTIN|GST\s*(?:No|Number|IN))[:\s]*([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][0-9A-Z][Z][0-9A-Z])",
        "gstr3b_taxable": r"(?:3B|GSTR[\-\s]*3B).*?(?:total\s+)?taxable\s+(?:value|turnover)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "gstr1_taxable": r"(?:GSTR[\-\s]*1).*?(?:total\s+)?taxable\s+(?:value|turnover)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "gstr2a_itc": r"(?:2A|GSTR[\-\s]*2A).*?(?:total\s+)?(?:ITC|input\s+tax\s+credit)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "gstr3b_itc": r"(?:3B|GSTR[\-\s]*3B).*?(?:total\s+)?(?:ITC|input\s+tax\s+credit)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "igst": r"(?:IGST)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "cgst": r"(?:CGST)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "sgst": r"(?:SGST|UTGST)\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
    }

    @staticmethod
    def _parse_amount(value: str) -> Optional[float]:
        """Convert Indian-format amount string to float."""
        if not value:
            return None
        cleaned = value.replace(",", "").replace("₹", "").replace("Rs", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None

    async def extract_gst_data(self, text: str) -> dict[str, Any]:
        """Extract GST-related figures from parsed document text."""
        data: dict[str, Any] = {}
        text_combined = text  # keep original case for GSTIN

        for field, pattern in self.GST_PATTERNS.items():
            matches = re.findall(pattern, text_combined, re.IGNORECASE | re.DOTALL)
            if matches:
                if field == "gstin":
                    data[field] = list(set(matches))  # unique GSTINs
                else:
                    data[field] = self._parse_amount(matches[-1])

        return data

    async def reconcile_gstr2a_vs_3b(
        self,
        gstr2a_itc: Optional[float],
        gstr3b_itc: Optional[float],
    ) -> dict[str, Any]:
        """Compare ITC claimed in GSTR-3B against auto-populated GSTR-2A.

        A significant excess claim (3B > 2A) may indicate:
        - Fake invoices
        - Non-existent suppliers
        - Circular trading
        """
        if gstr2a_itc is None or gstr3b_itc is None:
            return {
                "status": "insufficient_data",
                "message": "GSTR-2A or GSTR-3B ITC data not available for reconciliation.",
                "risk_flag": False,
            }

        diff = gstr3b_itc - gstr2a_itc
        pct_diff = (diff / gstr2a_itc * 100) if gstr2a_itc > 0 else 0

        if pct_diff > 20:
            risk_level = "critical"
            message = (
                f"ITC claimed in GSTR-3B (₹{gstr3b_itc:,.0f}) exceeds GSTR-2A "
                f"(₹{gstr2a_itc:,.0f}) by {pct_diff:.1f}%. "
                "Possible fake invoices or non-existent suppliers."
            )
        elif pct_diff > 10:
            risk_level = "high"
            message = (
                f"ITC mismatch of {pct_diff:.1f}% between GSTR-3B and GSTR-2A. "
                "Needs verification — may indicate timing differences or unmatched invoices."
            )
        elif pct_diff > 5:
            risk_level = "medium"
            message = f"Minor ITC mismatch of {pct_diff:.1f}% — likely timing differences."
        else:
            risk_level = "low"
            message = "ITC reconciliation within acceptable limits."

        return {
            "status": "analyzed",
            "gstr2a_itc": gstr2a_itc,
            "gstr3b_itc": gstr3b_itc,
            "difference": round(diff, 2),
            "difference_pct": round(pct_diff, 2),
            "risk_level": risk_level,
            "risk_flag": pct_diff > 10,
            "message": message,
        }

    async def check_revenue_consistency(
        self,
        gstr1_revenue: Optional[float],
        gstr3b_revenue: Optional[float],
        books_revenue: Optional[float],
    ) -> dict[str, Any]:
        """Cross-check revenue across GSTR-1, GSTR-3B, and books of accounts.

        Discrepancies suggest revenue manipulation or under/over-reporting.
        """
        values = {
            "gstr1": gstr1_revenue,
            "gstr3b": gstr3b_revenue,
            "books": books_revenue,
        }
        available = {k: v for k, v in values.items() if v is not None}

        if len(available) < 2:
            return {
                "status": "insufficient_data",
                "message": "Need at least 2 of GSTR-1, GSTR-3B, and books revenue for comparison.",
                "risk_flag": False,
            }

        flags: list[dict] = []

        # Compare GSTR-1 vs GSTR-3B
        if gstr1_revenue and gstr3b_revenue:
            diff_pct = abs(gstr1_revenue - gstr3b_revenue) / max(gstr1_revenue, 1) * 100
            if diff_pct > 10:
                flags.append({
                    "comparison": "GSTR-1 vs GSTR-3B",
                    "gstr1": gstr1_revenue,
                    "gstr3b": gstr3b_revenue,
                    "diff_pct": round(diff_pct, 2),
                    "severity": "high" if diff_pct > 20 else "medium",
                    "message": f"Revenue mismatch of {diff_pct:.1f}% between GSTR-1 and GSTR-3B.",
                })

        # Compare books vs GST returns
        gst_revenue = gstr3b_revenue or gstr1_revenue
        if books_revenue and gst_revenue:
            diff_pct = abs(books_revenue - gst_revenue) / max(books_revenue, 1) * 100
            if diff_pct > 15:
                flags.append({
                    "comparison": "Books vs GST Returns",
                    "books": books_revenue,
                    "gst": gst_revenue,
                    "diff_pct": round(diff_pct, 2),
                    "severity": "critical" if diff_pct > 30 else "high",
                    "message": (
                        f"Books revenue (₹{books_revenue:,.0f}) differs from GST returns "
                        f"(₹{gst_revenue:,.0f}) by {diff_pct:.1f}%. Possible revenue inflation."
                    ),
                })

        return {
            "status": "analyzed",
            "values": available,
            "flags": flags,
            "risk_flag": len(flags) > 0,
            "overall_risk": "critical" if any(f["severity"] == "critical" for f in flags)
                           else "high" if any(f["severity"] == "high" for f in flags)
                           else "low",
        }

    async def detect_circular_trading(
        self, supplier_gstins: list[str], customer_gstins: list[str]
    ) -> dict[str, Any]:
        """Detect if same entities appear as both suppliers and customers.

        Circular trading = A sells to B, B sells to C, C sells back to A.
        Same GSTIN appearing in both inward and outward supplies is a red flag.
        """
        if not supplier_gstins or not customer_gstins:
            return {
                "status": "insufficient_data",
                "circular_entities": [],
                "risk_flag": False,
            }

        supplier_set = set(supplier_gstins)
        customer_set = set(customer_gstins)
        overlap = supplier_set & customer_set

        if overlap:
            return {
                "status": "flagged",
                "circular_entities": list(overlap),
                "count": len(overlap),
                "risk_flag": True,
                "risk_level": "critical" if len(overlap) > 2 else "high",
                "message": (
                    f"{len(overlap)} entity(ies) found in both supplier and customer lists. "
                    "This strongly indicates circular trading patterns."
                ),
            }

        return {
            "status": "clean",
            "circular_entities": [],
            "risk_flag": False,
            "message": "No circular trading patterns detected.",
        }

    async def full_analysis(
        self,
        extracted_gst_data: dict[str, Any],
        books_revenue: Optional[float] = None,
        supplier_gstins: list[str] | None = None,
        customer_gstins: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run complete GST analysis pipeline."""
        itc_reconciliation = await self.reconcile_gstr2a_vs_3b(
            extracted_gst_data.get("gstr2a_itc"),
            extracted_gst_data.get("gstr3b_itc"),
        )

        revenue_check = await self.check_revenue_consistency(
            extracted_gst_data.get("gstr1_taxable"),
            extracted_gst_data.get("gstr3b_taxable"),
            books_revenue,
        )

        circular = await self.detect_circular_trading(
            supplier_gstins or [],
            customer_gstins or [],
        )

        # Aggregate risk
        risk_flags = []
        if itc_reconciliation.get("risk_flag"):
            risk_flags.append(f"ITC Mismatch: {itc_reconciliation['message']}")
        if revenue_check.get("risk_flag"):
            for f in revenue_check.get("flags", []):
                risk_flags.append(f["message"])
        if circular.get("risk_flag"):
            risk_flags.append(f"Circular Trading: {circular['message']}")

        overall_risk = "critical" if any("critical" in str(r).lower() for r in [
            itc_reconciliation.get("risk_level"),
            revenue_check.get("overall_risk"),
            circular.get("risk_level"),
        ]) else "high" if risk_flags else "low"

        return {
            "itc_reconciliation": itc_reconciliation,
            "revenue_consistency": revenue_check,
            "circular_trading": circular,
            "risk_flags": risk_flags,
            "overall_gst_risk": overall_risk,
            "gstins_found": extracted_gst_data.get("gstin", []),
        }
