"""Risk Scorer — orchestrates the ML model, Five Cs evaluation, and due diligence integration.

Key hackathon requirements addressed:
  1. Five Cs of Credit (Character, Capacity, Capital, Collateral, Conditions)
  2. Due diligence notes ADJUST the final risk score
  3. DSCR-based loan limit recommendation (not just revenue × 0.25)
  4. Explicit, transparent decision explanation ("Rejected due to X despite Y")
  5. GST analysis and banking health integration
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.pipelines.prediction_service import PredictionService
from app.pipelines.explainability import SHAPExplainer
from app.services.llm_summarizer import LLMSummarizer

logger = logging.getLogger(__name__)


class RiskScorer:
    """Evaluate a company's credit risk using the Five Cs framework + ML model."""

    def __init__(self):
        self.predictor = PredictionService()
        self.explainer = SHAPExplainer()
        self.summarizer = LLMSummarizer()

    # ── Five Cs Sub-Scores ────────────────────────────────
    def score_character(
        self,
        litigation: list[dict],
        news_sentiment: str,
        promoter_history: dict | None = None,
        mca_flags: list[str] | None = None,
        cibil_data: dict | None = None,
    ) -> tuple[float, list[str]]:
        """Character = integrity & track record (0-100). Returns (score, reasons)."""
        score = 75.0
        reasons: list[str] = []

        # Deduct for litigation
        for case in litigation:
            impact = case.get("risk_impact", "low")
            source = case.get("detected_from", case.get("data_source", "secondary research"))
            deduction = {"critical": 20, "high": 12, "medium": 6, "low": 2}.get(impact, 2)
            score -= deduction
            if impact in ("critical", "high"):
                reasons.append(f"Litigation ({impact}, found in {source}): {case.get('summary', 'N/A')[:80]}")

        # News sentiment
        if news_sentiment == "negative":
            score -= 10
            reasons.append("Negative news sentiment detected in media coverage (web research).")
        elif news_sentiment == "positive":
            score += 5

        # MCA flags (director disqualification, filing defaults)
        if mca_flags:
            for flag in mca_flags:
                score -= 8
                reasons.append(f"MCA: {flag}")

        # CIBIL / credit bureau
        if cibil_data:
            if cibil_data.get("negative_indicators", 0) > 0:
                score -= 15
                reasons.append(f"Adverse CIBIL indicators found ({cibil_data['negative_indicators']} negative).")
            if cibil_data.get("ratings_found"):
                for rating in cibil_data["ratings_found"]:
                    if any(bad in rating.upper() for bad in ["D", "C", "NEGATIVE"]):
                        score -= 10
                        reasons.append(f"Poor credit rating: {rating}")

        # Promoter track record
        if promoter_history:
            exp = promoter_history.get("years_experience", 0)
            if exp > 10:
                score += 5
            if promoter_history.get("prior_defaults"):
                score -= 15
                reasons.append("Promoter has prior default history.")

        return max(0, min(100, score)), reasons

    def score_capacity(self, financials: dict[str, Any]) -> tuple[float, list[str]]:
        """Capacity = ability to repay (cash flow, margins). Returns (score, reasons)."""
        score = 50.0
        reasons: list[str] = []

        icr = financials.get("interest_coverage")
        if icr is not None:
            if icr > 3:
                score += 25
                reasons.append(f"Strong interest coverage ratio ({icr:.1f}x).")
            elif icr > 1.5:
                score += 10
            else:
                score -= 15
                reasons.append(f"Weak interest coverage ({icr:.1f}x) — debt service stress.")

        npm = financials.get("net_profit_margin")
        if npm is not None:
            if npm > 0.15:
                score += 15
            elif npm > 0.05:
                score += 5
            elif npm < 0:
                score -= 15
                reasons.append(f"Negative profit margin ({npm:.1%}) — company is loss-making.")
            else:
                score -= 10
                reasons.append(f"Thin profit margin ({npm:.1%}).")

        ocf = financials.get("operating_cash_flow")
        if ocf is not None:
            if ocf > 0:
                score += 10
            else:
                score -= 10
                reasons.append("Negative operating cash flow.")

        # DSCR check
        dscr = financials.get("debt_service_coverage")
        if dscr is not None:
            if dscr > 2.0:
                score += 10
            elif dscr < 1.0:
                score -= 15
                reasons.append(f"DSCR below 1 ({dscr:.2f}x) — cannot service debt from operations.")

        return max(0, min(100, score)), reasons

    def score_capital(self, financials: dict[str, Any]) -> tuple[float, list[str]]:
        """Capital = owner's stake and equity cushion. Returns (score, reasons)."""
        score = 50.0
        reasons: list[str] = []

        der = financials.get("debt_equity_ratio")
        if der is not None:
            if der < 1:
                score += 30
                reasons.append(f"Conservative leverage (D/E: {der:.2f}x).")
            elif der < 2:
                score += 10
            elif der > 3:
                score -= 25
                reasons.append(f"Highly leveraged (D/E: {der:.2f}x) — excessive debt.")
            else:
                score -= 20

        roe = financials.get("return_on_equity")
        if roe is not None:
            if roe > 0.12:
                score += 15
            elif roe < 0:
                score -= 10
                reasons.append("Negative return on equity.")

        equity = financials.get("equity")
        if equity is not None and equity < 0:
            score -= 30
            reasons.append("Negative net worth — technically insolvent.")

        return max(0, min(100, score)), reasons

    def score_collateral(self, collateral_data: dict | None = None) -> tuple[float, list[str]]:
        """Collateral = security / asset coverage. Returns (score, reasons)."""
        if collateral_data is None:
            return 50.0, ["Collateral data not provided — neutral score assigned."]

        coverage = collateral_data.get("coverage_ratio", 1.0)
        reasons: list[str] = []
        if coverage >= 2.0:
            score = 90.0
            reasons.append(f"Strong collateral coverage ({coverage:.1f}x).")
        elif coverage >= 1.5:
            score = 70.0
        elif coverage >= 1.0:
            score = 50.0
        else:
            score = 30.0
            reasons.append(f"Insufficient collateral coverage ({coverage:.1f}x).")

        return score, reasons

    def score_conditions(
        self,
        sector_risk: dict[str, Any],
        gst_risk: str | None = None,
        banking_health: float | None = None,
    ) -> tuple[float, list[str]]:
        """Conditions = macro / sector / GST / banking environment. Returns (score, reasons)."""
        score = 50.0
        reasons: list[str] = []

        label = sector_risk.get("risk_label", "medium")
        if label == "low":
            score += 30
        elif label == "high":
            score -= 20
            reasons.append(f"Sector classified as high-risk ({sector_risk.get('sector', 'N/A')}).")
        if sector_risk.get("is_cyclical"):
            score -= 5

        # GST analysis risk
        if gst_risk == "critical":
            score -= 25
            reasons.append("Critical GST irregularities detected (ITC mismatch / circular trading).")
        elif gst_risk == "high":
            score -= 15
            reasons.append("High GST risk — revenue/ITC discrepancies found.")

        # Banking health
        if banking_health is not None:
            if banking_health >= 80:
                score += 10
            elif banking_health < 40:
                score -= 15
                reasons.append(f"Poor banking health score ({banking_health:.0f}/100).")

        return max(0, min(100, score)), reasons

    # ── Due Diligence Integration ─────────────────────────
    def adjust_for_due_diligence(
        self, base_score: float, notes: list[dict]
    ) -> tuple[float, list[str]]:
        """Adjust risk score based on credit officer's qualitative notes.

        Categories that INCREASE risk (lower score):
        - Factory at low capacity utilization
        - Management concerns
        - Legal red flags from site visits

        Categories that DECREASE risk (higher score):
        - Strong management confidence
        - Good operational observations
        - Positive market position observations
        """
        if not notes:
            return base_score, []

        adjustment = 0.0
        reasons: list[str] = []

        # Keywords that indicate negative observations
        negative_kw = [
            "low capacity", "underutiliz", "concern", "poor", "weak", "decline",
            "dispute", "risk", "default", "delay", "stress", "negative",
            "shut", "closed", "idle", "old machinery", "obsolete",
        ]
        # Keywords that indicate positive observations
        positive_kw = [
            "strong", "excellent", "efficient", "modern", "growth", "expand",
            "profit", "healthy", "clean", "good", "experienced", "diversif",
            "export", "reputed", "well managed", "full capacity",
        ]

        for note in notes:
            content = (note.get("content") or "").lower()
            category = (note.get("category") or "").lower()

            neg_hits = sum(1 for kw in negative_kw if kw in content)
            pos_hits = sum(1 for kw in positive_kw if kw in content)

            # Weight by category importance
            cat_weight = {
                "management": 1.5,
                "financial": 1.3,
                "operational": 1.2,
                "legal": 1.4,
                "market": 1.1,
                "other": 1.0,
            }.get(category, 1.0)

            if neg_hits > pos_hits:
                impact = -min(neg_hits * 2.5 * cat_weight, 12)
                adjustment += impact
                reasons.append(
                    f"[{category}] Negative observation: \"{note.get('content', '')[:80]}\" (score impact: {impact:+.1f})"
                )
            elif pos_hits > neg_hits:
                impact = min(pos_hits * 1.5 * cat_weight, 8)
                adjustment += impact
                reasons.append(
                    f"[{category}] Positive observation: \"{note.get('content', '')[:80]}\" (score impact: {impact:+.1f})"
                )

        adjusted = max(0, min(100, base_score + adjustment))
        return adjusted, reasons

    # ── Loan Limit Calculation ────────────────────────────
    def calculate_loan_limit(
        self,
        financials: dict[str, Any],
        requested_amount: float | None = None,
        decision: str = "approve",
    ) -> dict[str, Any]:
        """Calculate recommended loan amount using DSCR-based methodology.

        Logic:
        1. DSCR-based limit = EBITDA × (DSCR threshold factor) × tenure factor
        2. Revenue-based cap = 25% of revenue
        3. Equity-based cap = 3x equity
        4. Final = min(above limits, requested amount if provided)
        """
        if decision == "reject":
            return {
                "recommended_amount": 0,
                "methodology": "Rejected — no loan recommended.",
                "limits": {},
            }

        ebitda = financials.get("ebitda") or 0
        revenue = financials.get("revenue") or 0
        equity = financials.get("equity") or 0
        ie = financials.get("interest_expense") or 1

        limits = {}

        # DSCR-based limit (most rigorous)
        net_cash_for_debt = max(ebitda - (ebitda * 0.3), 0)  # 30% margin
        dscr_limit = net_cash_for_debt * 5  # ~5 years of debt service capacity
        limits["dscr_based"] = round(dscr_limit, 2)

        # Revenue-based cap
        revenue_limit = revenue * 0.25
        limits["revenue_based"] = round(revenue_limit, 2)

        # Equity-based cap (max leverage)
        equity_limit = max(equity * 3, 0)
        limits["equity_based"] = round(equity_limit, 2)

        # Take the minimum of limits
        computed_limits = [v for v in limits.values() if v > 0]
        computed_max = min(computed_limits) if computed_limits else 0

        # If requested amount is available, cap at computed limit
        if requested_amount and requested_amount > 0:
            recommended = min(requested_amount, computed_max)
        else:
            recommended = computed_max

        methodology = (
            f"DSCR-based limit: ₹{dscr_limit:,.0f} | "
            f"Revenue cap (25%): ₹{revenue_limit:,.0f} | "
            f"Equity cap (3x): ₹{equity_limit:,.0f} → "
            f"Recommended: ₹{recommended:,.0f}"
        )

        return {
            "recommended_amount": round(recommended, 2),
            "methodology": methodology,
            "limits": limits,
        }

    # ── Aggregation ───────────────────────────────────────
    async def compute(
        self,
        financials: dict[str, Any],
        litigation: list[dict],
        news_sentiment: str,
        sector_risk: dict[str, Any],
        collateral_data: dict | None = None,
        due_diligence_notes: list[dict] | None = None,
        gst_analysis: dict | None = None,
        banking_health: dict | None = None,
        mca_flags: list[str] | None = None,
        cibil_data: dict | None = None,
        requested_amount: float | None = None,
    ) -> dict[str, Any]:
        """Compute overall risk score and recommendation."""

        # Compute Five Cs with reasons
        character, char_reasons = self.score_character(
            litigation, news_sentiment, mca_flags=mca_flags, cibil_data=cibil_data
        )
        capacity, cap_reasons = self.score_capacity(financials)
        capital, capl_reasons = self.score_capital(financials)
        collateral, coll_reasons = self.score_collateral(collateral_data)

        gst_risk = (gst_analysis or {}).get("overall_gst_risk")
        bh_score = (banking_health or {}).get("banking_health_score")
        conditions, cond_reasons = self.score_conditions(sector_risk, gst_risk, bh_score)

        # Weighted overall
        weights = {"character": 0.20, "capacity": 0.30, "capital": 0.20, "collateral": 0.15, "conditions": 0.15}
        overall = (
            character * weights["character"]
            + capacity * weights["capacity"]
            + capital * weights["capital"]
            + collateral * weights["collateral"]
            + conditions * weights["conditions"]
        )

        # ML-based prediction (overlay)
        ml_score = None
        shap_values = {}
        feature_importance = []
        try:
            ml_result = self.predictor.predict(financials)
            ml_score = ml_result.get("risk_score")
            shap_values = self.explainer.explain(financials)
            feature_importance = self.explainer.feature_importance(financials)
        except Exception as e:
            logger.warning(f"ML prediction not available: {e}")

        # Blend ML score if available (60% rule-based, 40% ML)
        if ml_score is not None:
            overall = overall * 0.6 + ml_score * 0.4

        # Apply due diligence adjustments
        dd_reasons: list[str] = []
        if due_diligence_notes:
            overall, dd_reasons = self.adjust_for_due_diligence(overall, due_diligence_notes)

        # Risk grade and decision
        grade = self._grade(overall)
        decision = "approve" if overall >= 60 else ("refer" if overall >= 40 else "reject")

        # Loan limit (DSCR-based)
        loan_calc = self.calculate_loan_limit(financials, requested_amount, decision)
        recommended_amount = loan_calc["recommended_amount"]
        recommended_rate = self._suggest_rate(overall)

        # Collect ALL reasons for transparent explanation
        all_reasons = {
            "character": char_reasons,
            "capacity": cap_reasons,
            "capital": capl_reasons,
            "collateral": coll_reasons,
            "conditions": cond_reasons,
            "due_diligence": dd_reasons,
        }

        # Flatten reasons into a single list for the API response
        flat_reasons = []
        for category_reasons in all_reasons.values():
            flat_reasons.extend(category_reasons)

        # Build explicit decision explanation
        decision_explanation = self._build_decision_explanation(
            decision, overall, grade, all_reasons, loan_calc,
            gst_analysis, banking_health, recommended_rate
        )

        # Also get LLM-generated explanation
        llm_explanation = ""
        try:
            llm_explanation = await self.summarizer.generate_risk_explanation(shap_values, overall)
        except Exception as e:
            logger.warning(f"LLM explanation failed: {e}")

        return {
            "overall_score": round(overall, 2),
            "risk_grade": grade,
            "character_score": round(character, 2),
            "capacity_score": round(capacity, 2),
            "capital_score": round(capital, 2),
            "collateral_score": round(collateral, 2),
            "conditions_score": round(conditions, 2),
            "recommended_amount": recommended_amount,
            "recommended_rate": recommended_rate,
            "recommended_tenure": 60 if decision == "approve" else (36 if decision == "refer" else None),
            "decision": decision,
            "decision_explanation": decision_explanation,
            "loan_limit_methodology": loan_calc["methodology"],
            "loan_limits": loan_calc["limits"],
            "shap_values": shap_values,
            "feature_importance": feature_importance,
            "explanation": llm_explanation,
            "risk_reasons": flat_reasons,
            "gst_risk": gst_risk,
            "banking_health_score": bh_score,
        }

    def _build_decision_explanation(
        self,
        decision: str,
        score: float,
        grade: str,
        reasons: dict[str, list[str]],
        loan_calc: dict,
        gst_analysis: dict | None,
        banking_health: dict | None,
        rate: float,
    ) -> str:
        """Build transparent, explicit decision explanation as required by hackathon.

        Example: "Rejected due to high litigation risk found in secondary research
        despite strong GST flows."
        """
        # Collect all negative and positive factors
        negatives: list[str] = []
        positives: list[str] = []

        for category, category_reasons in reasons.items():
            for r in category_reasons:
                r_lower = r.lower()
                if any(kw in r_lower for kw in ["negative", "weak", "poor", "critical", "high risk",
                                                   "decline", "adverse", "insolvent", "default",
                                                   "low capacity", "insufficient"]):
                    negatives.append(r)
                elif any(kw in r_lower for kw in ["strong", "positive", "good", "conservative",
                                                    "comfortable", "healthy"]):
                    positives.append(r)

        # GST specifics
        if gst_analysis and gst_analysis.get("overall_gst_risk") in ("critical", "high"):
            flags = gst_analysis.get("risk_flags", [])
            negatives.extend(flags[:2])

        # Banking health
        if banking_health and banking_health.get("banking_health_score", 100) < 40:
            negatives.append("Poor banking transaction health detected.")

        # Build explanation
        if decision == "reject":
            neg_text = "; ".join(negatives[:3]) if negatives else "multiple risk factors"
            pos_text = ""
            if positives:
                pos_text = f" despite {positives[0].lower()}"
            explanation = (
                f"REJECTED (Score: {score:.1f}/100, Grade: {grade}). "
                f"Rejected due to {neg_text}{pos_text}. "
                f"The risk profile does not meet the minimum threshold for lending. "
                f"Key negative factors sourced from financial analysis, web research, "
                f"and regulatory data were deterministic in this decision."
            )
        elif decision == "refer":
            explanation = (
                f"REFERRED FOR REVIEW (Score: {score:.1f}/100, Grade: {grade}). "
                f"The application shows mixed signals — "
            )
            if positives:
                explanation += f"Positive: {positives[0]} "
            if negatives:
                explanation += f"However: {negatives[0]} "
            explanation += "Recommend senior credit committee review."
        else:
            explanation = (
                f"APPROVED (Score: {score:.1f}/100, Grade: {grade}). "
                f"Recommended loan amount: ₹{loan_calc['recommended_amount']:,.0f} at {rate}% p.a. "
                f"Basis: {loan_calc['methodology']}. "
            )
            if positives:
                explanation += f"Key strengths: {'; '.join(positives[:2])}. "
            if negatives:
                explanation += f"Conditions/mitigants to monitor: {'; '.join(negatives[:2])}."

        return explanation

    @staticmethod
    def _grade(score: float) -> str:
        if score >= 85:
            return "AAA"
        elif score >= 75:
            return "AA"
        elif score >= 65:
            return "A"
        elif score >= 55:
            return "BBB"
        elif score >= 45:
            return "BB"
        elif score >= 35:
            return "B"
        elif score >= 25:
            return "C"
        return "D"

    @staticmethod
    def _suggest_rate(score: float) -> float:
        """Map risk score to indicative interest rate (Indian MCLR-based)."""
        if score >= 80:
            return 9.0   # AAA/AA tier
        elif score >= 65:
            return 11.0  # A tier
        elif score >= 50:
            return 13.5  # BBB tier
        elif score >= 35:
            return 16.0  # BB/B tier
        return 18.0      # High risk
