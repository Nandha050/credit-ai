"""Risk Scorer — orchestrates the ML model and Five Cs evaluation."""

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
    def score_character(self, litigation: list[dict], news_sentiment: str, promoter_history: dict | None = None) -> float:
        """Character = integrity & track record (0-100)."""
        score = 75.0
        # Deduct for litigation
        for case in litigation:
            impact = case.get("risk_impact", "low")
            deduction = {"critical": 20, "high": 12, "medium": 6, "low": 2}.get(impact, 2)
            score -= deduction
        # News sentiment
        if news_sentiment == "negative":
            score -= 10
        elif news_sentiment == "positive":
            score += 5
        return max(0, min(100, score))

    def score_capacity(self, financials: dict[str, Any]) -> float:
        """Capacity = ability to repay (cash flow, margins)."""
        score = 50.0
        icr = financials.get("interest_coverage")
        if icr is not None:
            if icr > 3:
                score += 25
            elif icr > 1.5:
                score += 10
            else:
                score -= 15

        npm = financials.get("net_profit_margin")
        if npm is not None:
            if npm > 0.15:
                score += 15
            elif npm > 0.05:
                score += 5
            else:
                score -= 10

        ocf = financials.get("operating_cash_flow")
        if ocf is not None and ocf > 0:
            score += 10
        return max(0, min(100, score))

    def score_capital(self, financials: dict[str, Any]) -> float:
        """Capital = owner's stake and equity cushion."""
        score = 50.0
        der = financials.get("debt_equity_ratio")
        if der is not None:
            if der < 1:
                score += 30
            elif der < 2:
                score += 10
            else:
                score -= 20

        roe = financials.get("return_on_equity")
        if roe is not None and roe > 0.12:
            score += 15
        return max(0, min(100, score))

    def score_collateral(self, collateral_data: dict | None = None) -> float:
        """Collateral = security / asset coverage (placeholder)."""
        if collateral_data is None:
            return 50.0  # neutral when collateral data not provided
        coverage = collateral_data.get("coverage_ratio", 1.0)
        if coverage >= 2.0:
            return 90.0
        elif coverage >= 1.5:
            return 70.0
        elif coverage >= 1.0:
            return 50.0
        return 30.0

    def score_conditions(self, sector_risk: dict[str, Any]) -> float:
        """Conditions = macro / sector environment."""
        score = 50.0
        label = sector_risk.get("risk_label", "medium")
        if label == "low":
            score += 30
        elif label == "high":
            score -= 20
        if sector_risk.get("is_cyclical"):
            score -= 5
        return max(0, min(100, score))

    # ── Aggregation ───────────────────────────────────────
    async def compute(
        self,
        financials: dict[str, Any],
        litigation: list[dict],
        news_sentiment: str,
        sector_risk: dict[str, Any],
        collateral_data: dict | None = None,
    ) -> dict[str, Any]:
        """Compute overall risk score and recommendation."""

        character = self.score_character(litigation, news_sentiment)
        capacity = self.score_capacity(financials)
        capital = self.score_capital(financials)
        collateral = self.score_collateral(collateral_data)
        conditions = self.score_conditions(sector_risk)

        # Weighted overall
        weights = {"character": 0.20, "capacity": 0.30, "capital": 0.20, "collateral": 0.15, "conditions": 0.15}
        overall = (
            character * weights["character"]
            + capacity * weights["capacity"]
            + capital * weights["capital"]
            + collateral * weights["collateral"]
            + conditions * weights["conditions"]
        )

        # Risk grade mapping
        grade = self._grade(overall)
        decision = "approve" if overall >= 60 else ("refer" if overall >= 40 else "reject")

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

        # Blend ML score if available
        if ml_score is not None:
            overall = overall * 0.6 + ml_score * 0.4

        # Recommendation
        revenue = financials.get("revenue", 0) or 0
        recommended_amount = round(revenue * 0.25, 2) if decision == "approve" else 0
        recommended_rate = self._suggest_rate(overall)

        explanation = await self.summarizer.generate_risk_explanation(shap_values, overall)

        return {
            "overall_score": round(overall, 2),
            "risk_grade": self._grade(overall),
            "character_score": round(character, 2),
            "capacity_score": round(capacity, 2),
            "capital_score": round(capital, 2),
            "collateral_score": round(collateral, 2),
            "conditions_score": round(conditions, 2),
            "recommended_amount": recommended_amount,
            "recommended_rate": recommended_rate,
            "recommended_tenure": 60 if decision == "approve" else None,
            "decision": decision,
            "shap_values": shap_values,
            "feature_importance": feature_importance,
            "explanation": explanation,
        }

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
        """Map risk score to indicative interest rate."""
        if score >= 80:
            return 9.0
        elif score >= 65:
            return 11.0
        elif score >= 50:
            return 13.5
        elif score >= 35:
            return 16.0
        return 18.0
