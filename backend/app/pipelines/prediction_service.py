"""Prediction Service — loads trained model and serves predictions."""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any

import pandas as pd

from app.pipelines.feature_engineering import engineer_features, FEATURE_COLUMNS

logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).parent.parent.parent / "models" / "risk_model.pkl"


class PredictionService:
    """Load persisted XGBoost model and generate risk predictions."""

    def __init__(self):
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Model not found at {MODEL_PATH}. Run `python -m app.pipelines.model_training` first."
            )
        with open(MODEL_PATH, "rb") as f:
            self._model = pickle.load(f)
        logger.info("Risk model loaded.")

    def predict(self, financials: dict[str, Any], **kwargs) -> dict[str, Any]:
        """Predict risk score for a company.

        Parameters
        ----------
        financials : dict of financial metrics
        **kwargs : litigation_count, negative_news_count, sector_risk_score
        """
        self._load_model()

        features_df = engineer_features(
            financials,
            litigation_count=kwargs.get("litigation_count", 0),
            negative_news_count=kwargs.get("negative_news_count", 0),
            sector_risk_score=kwargs.get("sector_risk_score", 0.4),
        )

        score = float(self._model.predict(features_df)[0])
        score = max(0, min(100, round(score, 2)))

        return {
            "risk_score": score,
            "features_used": features_df.iloc[0].to_dict(),
        }

    def predict_batch(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Batch prediction for multiple companies."""
        return [self.predict(r) for r in records]
