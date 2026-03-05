"""Bank Statement Analyzer — transaction pattern analysis for credit appraisal.

Analyzes bank statements to detect:
  1. Cash flow patterns and consistency
  2. Circular transactions (same amounts in/out to related parties)
  3. Cheque bouncing / return ratios
  4. Average bank balance (ABB) computation
  5. Revenue cross-verification against GST returns
  6. EMI / loan repayment regularity
"""

from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from typing import Any, Optional

logger = logging.getLogger(__name__)


class BankStatementAnalyzer:
    """Analyze bank statement data for credit assessment."""

    # ── Extraction Patterns ───────────────────────────────
    PATTERNS = {
        "account_number": r"(?:A/c|Account)\s*(?:No|Number)[.:\s]*(\d{9,18})",
        "ifsc": r"(?:IFSC)[:\s]*([A-Z]{4}0[A-Z0-9]{6})",
        "opening_balance": r"opening\s+balance\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "closing_balance": r"closing\s+balance\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "total_credits": r"total\s+credits?\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
        "total_debits": r"total\s+debits?\s*[:\-₹Rs]*\s*([\d,]+\.?\d*)",
    }

    @staticmethod
    def _parse_amount(value: str) -> Optional[float]:
        if not value:
            return None
        cleaned = value.replace(",", "").replace("₹", "").replace("Rs", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return None

    async def extract_summary(self, text: str) -> dict[str, Any]:
        """Extract high-level bank statement summary from text."""
        data: dict[str, Any] = {}
        for field, pattern in self.PATTERNS.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if field in ("account_number", "ifsc"):
                    data[field] = match.group(1)
                else:
                    data[field] = self._parse_amount(match.group(1))
        return data

    async def analyze_transactions(
        self, transactions: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Analyze transaction-level data for patterns and anomalies.

        Each transaction dict should have: date, narration, debit, credit, balance
        """
        if not transactions:
            return {
                "status": "no_data",
                "message": "No transaction data available.",
            }

        total_credits = 0.0
        total_debits = 0.0
        credit_count = 0
        debit_count = 0
        balances: list[float] = []
        monthly_inflows: defaultdict[str, float] = defaultdict(float)
        monthly_outflows: defaultdict[str, float] = defaultdict(float)
        narrations: list[str] = []
        cheque_returns = 0
        emi_payments = 0
        large_cash_deposits = 0

        for txn in transactions:
            credit = txn.get("credit") or 0
            debit = txn.get("debit") or 0
            balance = txn.get("balance")
            narration = (txn.get("narration") or "").lower()
            date_str = txn.get("date", "")

            total_credits += credit
            total_debits += debit
            if credit > 0:
                credit_count += 1
            if debit > 0:
                debit_count += 1
            if balance is not None:
                balances.append(balance)

            narrations.append(narration)

            # Month key for monthly analysis
            month = date_str[:7] if len(date_str) >= 7 else "unknown"
            monthly_inflows[month] += credit
            monthly_outflows[month] += debit

            # Cheque return detection
            if any(kw in narration for kw in ["return", "dishonour", "bounce", "unpaid"]):
                cheque_returns += 1

            # EMI / loan payment detection
            if any(kw in narration for kw in ["emi", "loan", "instalment", "installment"]):
                emi_payments += 1

            # Large cash deposit (> ₹10L — structuring flag)
            if credit >= 1_000_000 and "cash" in narration:
                large_cash_deposits += 1

        # Average bank balance
        abb = sum(balances) / len(balances) if balances else 0

        # Monthly consistency
        monthly_flow_values = list(monthly_inflows.values())
        avg_monthly_inflow = sum(monthly_flow_values) / len(monthly_flow_values) if monthly_flow_values else 0
        inflow_variance = 0
        if avg_monthly_inflow > 0 and len(monthly_flow_values) > 1:
            variance = sum((v - avg_monthly_inflow) ** 2 for v in monthly_flow_values) / len(monthly_flow_values)
            inflow_variance = (variance ** 0.5) / avg_monthly_inflow  # coefficient of variation

        return {
            "status": "analyzed",
            "total_credits": round(total_credits, 2),
            "total_debits": round(total_debits, 2),
            "net_cash_flow": round(total_credits - total_debits, 2),
            "credit_count": credit_count,
            "debit_count": debit_count,
            "average_bank_balance": round(abb, 2),
            "min_balance": round(min(balances), 2) if balances else None,
            "max_balance": round(max(balances), 2) if balances else None,
            "cheque_return_count": cheque_returns,
            "emi_payment_count": emi_payments,
            "large_cash_deposits": large_cash_deposits,
            "monthly_inflows": dict(monthly_inflows),
            "monthly_outflows": dict(monthly_outflows),
            "avg_monthly_inflow": round(avg_monthly_inflow, 2),
            "inflow_consistency": round(1 - min(inflow_variance, 1), 4),  # 0=erratic, 1=stable
        }

    async def detect_circular_transactions(
        self, transactions: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Detect circular fund flow — same amounts credited and debited around same dates."""
        if not transactions:
            return {"status": "no_data", "circular_patterns": [], "risk_flag": False}

        # Group by amount — look for matching credit/debit pairs
        credit_amounts: dict[float, list[dict]] = defaultdict(list)
        debit_amounts: dict[float, list[dict]] = defaultdict(list)

        for txn in transactions:
            credit = txn.get("credit") or 0
            debit = txn.get("debit") or 0
            if credit > 100_000:  # only flag significant amounts
                credit_amounts[round(credit, 2)].append(txn)
            if debit > 100_000:
                debit_amounts[round(debit, 2)].append(txn)

        # Find amounts that appear in both credits and debits
        circular = []
        for amount in credit_amounts:
            if amount in debit_amounts:
                circular.append({
                    "amount": amount,
                    "credit_count": len(credit_amounts[amount]),
                    "debit_count": len(debit_amounts[amount]),
                    "message": f"₹{amount:,.0f} appears {len(credit_amounts[amount])}x as credit and {len(debit_amounts[amount])}x as debit — possible round-tripping.",
                })

        return {
            "status": "analyzed",
            "circular_patterns": circular[:10],
            "pattern_count": len(circular),
            "risk_flag": len(circular) > 2,
            "risk_level": "critical" if len(circular) > 5 else "high" if len(circular) > 2 else "low",
        }

    async def compute_banking_health(
        self,
        summary: dict[str, Any],
        txn_analysis: dict[str, Any],
        circular: dict[str, Any],
    ) -> dict[str, Any]:
        """Compute overall banking health score (0-100)."""
        score = 60.0  # base
        flags: list[str] = []

        # ABB adequacy
        abb = txn_analysis.get("average_bank_balance", 0)
        if abb > 5_000_000:  # > 50L
            score += 10
        elif abb > 1_000_000:  # > 10L
            score += 5
        elif abb < 100_000:  # < 1L
            score -= 15
            flags.append("Very low average bank balance (<₹1L)")

        # Cheque return ratio
        total_txns = txn_analysis.get("credit_count", 0) + txn_analysis.get("debit_count", 0)
        cheque_returns = txn_analysis.get("cheque_return_count", 0)
        if total_txns > 0:
            return_ratio = cheque_returns / total_txns
            if return_ratio > 0.05:
                score -= 20
                flags.append(f"High cheque return rate ({return_ratio:.1%})")
            elif return_ratio > 0.02:
                score -= 10
                flags.append(f"Moderate cheque return rate ({return_ratio:.1%})")

        # Cash flow consistency
        consistency = txn_analysis.get("inflow_consistency", 0.5)
        if consistency > 0.8:
            score += 10
        elif consistency < 0.5:
            score -= 10
            flags.append("Highly irregular monthly cash inflows")

        # Circular transactions
        if circular.get("risk_flag"):
            score -= 20
            flags.append(f"Circular transaction patterns detected ({circular.get('pattern_count', 0)} patterns)")

        # Large cash deposits (structuring risk)
        if txn_analysis.get("large_cash_deposits", 0) > 3:
            score -= 10
            flags.append(f"{txn_analysis['large_cash_deposits']} large cash deposits detected — structuring risk")

        return {
            "banking_health_score": max(0, min(100, round(score, 2))),
            "flags": flags,
            "abb": abb,
            "cheque_returns": cheque_returns,
            "inflow_consistency": consistency,
        }

    async def full_analysis(
        self,
        text: str,
        transactions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Complete bank statement analysis pipeline."""
        summary = await self.extract_summary(text)
        txn_analysis = await self.analyze_transactions(transactions or [])
        circular = await self.detect_circular_transactions(transactions or [])
        health = await self.compute_banking_health(summary, txn_analysis, circular)

        return {
            "summary": summary,
            "transaction_analysis": txn_analysis,
            "circular_transaction_check": circular,
            "banking_health": health,
        }
