"""SHAP Explainability — generate feature explanations for risk predictions."""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any

import numpy as np

from app.pipelines.feature_engineering import engineer_features, FEATURE_COLUMNS

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).parent.parent.parent / "models" / "risk_model.pkl"


class SHAPExplainer:
    """Generate SHAP-based explanations for credit risk predictions."""

    def __init__(self):
        self._model = None
        self._explainer = None

    def _load(self):
        if self._model is not None:
            return
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}.")
        with open(MODEL_PATH, "rb") as f:
            self._model = pickle.load(f)

        try:
            import shap
            self._explainer = shap.TreeExplainer(self._model)
            logger.info("SHAP TreeExplainer initialised.")
        except ImportError:
            logger.warning("SHAP library not installed — explainability limited.")
            self._explainer = None

    def explain(self, financials: dict[str, Any], **kwargs) -> dict[str, float]:
        """Return SHAP values for each feature.

        Returns dict of {feature_name: shap_value}.
        """
        self._load()
        if self._explainer is None:
            return {}

        import shap

        features_df = engineer_features(
            financials,
            litigation_count=kwargs.get("litigation_count", 0),
            negative_news_count=kwargs.get("negative_news_count", 0),
            sector_risk_score=kwargs.get("sector_risk_score", 0.4),
        )

        shap_values = self._explainer.shap_values(features_df)
        if isinstance(shap_values, list):
            shap_values = shap_values[0]

        shap_array = np.array(shap_values).flatten()
        return {
            col: round(float(val), 4)
            for col, val in zip(FEATURE_COLUMNS, shap_array)
        }

    def feature_importance(self, financials: dict[str, Any], **kwargs) -> list[dict[str, Any]]:
        """Return sorted list of feature importances from SHAP."""
        shap_vals = self.explain(financials, **kwargs)
        if not shap_vals:
            # Fallback to model's built-in feature importance
            self._load()
            if self._model is not None:
                importances = self._model.feature_importances_
                return sorted(
                    [{"feature": f, "importance": round(float(v), 4)} for f, v in zip(FEATURE_COLUMNS, importances)],
                    key=lambda x: abs(x["importance"]),
                    reverse=True,
                )
            return []

        return sorted(
            [{"feature": f, "shap_value": v} for f, v in shap_vals.items()],
            key=lambda x: abs(x["shap_value"]),
            reverse=True,
        )

    def explain_decision(self, financials: dict[str, Any], **kwargs) -> dict[str, Any]:
        """High-level decision explanation with top risk factors."""
        importance = self.feature_importance(financials, **kwargs)
        top_positive = [f for f in importance if f.get("shap_value", 0) > 0][:3]
        top_negative = [f for f in importance if f.get("shap_value", 0) < 0][:3]

        return {
            "top_risk_increasing": top_positive,
            "top_risk_decreasing": top_negative,
            "total_features": len(importance),
        }
