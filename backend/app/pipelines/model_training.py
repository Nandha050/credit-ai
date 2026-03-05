"""Model Training — train XGBoost credit risk model."""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    roc_auc_score,
    mean_squared_error,
)
from xgboost import XGBRegressor

from app.pipelines.feature_engineering import FEATURE_COLUMNS

logger = logging.getLogger(__name__)

MODEL_DIR = Path(__file__).parent.parent.parent / "models"
MODEL_PATH = MODEL_DIR / "risk_model.pkl"


def generate_synthetic_data(n_samples: int = 1000) -> pd.DataFrame:
    """Generate synthetic training data for development / testing."""
    np.random.seed(42)

    data = {
        "revenue": np.random.lognormal(mean=18, sigma=2, size=n_samples),
        "ebitda": np.random.lognormal(mean=16, sigma=2, size=n_samples),
        "net_profit": np.random.normal(loc=5e6, scale=3e6, size=n_samples),
        "total_assets": np.random.lognormal(mean=19, sigma=1.5, size=n_samples),
        "total_liabilities": np.random.lognormal(mean=18, sigma=1.8, size=n_samples),
        "equity": np.random.lognormal(mean=17, sigma=1.5, size=n_samples),
        "current_ratio": np.random.uniform(0.5, 4.0, size=n_samples),
        "debt_equity_ratio": np.random.uniform(0.1, 5.0, size=n_samples),
        "interest_coverage": np.random.uniform(0.5, 15.0, size=n_samples),
        "net_profit_margin": np.random.uniform(-0.2, 0.4, size=n_samples),
        "return_on_equity": np.random.uniform(-0.1, 0.5, size=n_samples),
        "return_on_assets": np.random.uniform(-0.05, 0.25, size=n_samples),
        "revenue_growth": np.random.uniform(-0.3, 1.0, size=n_samples),
        "profit_growth": np.random.uniform(-0.5, 1.5, size=n_samples),
        "asset_turnover": np.random.uniform(0.2, 2.0, size=n_samples),
        "debt_service_coverage": np.random.uniform(0.3, 10.0, size=n_samples),
        "working_capital_ratio": np.random.uniform(-0.2, 0.5, size=n_samples),
        "litigation_count": np.random.poisson(lam=1, size=n_samples),
        "negative_news_count": np.random.poisson(lam=2, size=n_samples),
        "sector_risk_score": np.random.uniform(0.1, 0.8, size=n_samples),
        "gst_risk_flag": np.random.choice([0.0, 0.3, 0.7, 1.0], size=n_samples, p=[0.6, 0.2, 0.1, 0.1]),
        "banking_health_score": np.random.uniform(0.2, 1.0, size=n_samples),
        "dd_sentiment_score": np.random.uniform(-0.5, 0.5, size=n_samples),
        "mca_flag_count": np.random.poisson(lam=0.3, size=n_samples),
    }

    df = pd.DataFrame(data)

    # Synthetic target: risk score 0-100 based on weighted formula
    df["risk_score"] = (
        df["interest_coverage"].clip(0, 10) / 10 * 18
        + df["current_ratio"].clip(0, 3) / 3 * 12
        + (1 - df["debt_equity_ratio"].clip(0, 5) / 5) * 12
        + df["net_profit_margin"].clip(-0.2, 0.4) / 0.4 * 12
        + df["return_on_equity"].clip(0, 0.5) / 0.5 * 8
        + (1 - df["sector_risk_score"]) * 8
        + (1 - df["litigation_count"].clip(0, 5) / 5) * 8
        + (1 - df["negative_news_count"].clip(0, 10) / 10) * 5
        + (1 - df["gst_risk_flag"]) * 7
        + df["banking_health_score"] * 5
        + (df["dd_sentiment_score"] + 0.5) * 3
        + (1 - df["mca_flag_count"].clip(0, 3) / 3) * 2
    ).clip(0, 100)

    # Add noise
    df["risk_score"] += np.random.normal(0, 3, size=n_samples)
    df["risk_score"] = df["risk_score"].clip(0, 100).round(2)

    return df


def train_model(data: pd.DataFrame | None = None) -> dict[str, Any]:
    """Train XGBoost risk scoring model.

    Returns metrics and saves model to disk.
    """
    if data is None:
        logger.info("No training data provided — generating synthetic data.")
        data = generate_synthetic_data()

    X = data[FEATURE_COLUMNS]
    y = data["risk_score"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        objective="reg:squarederror",
    )

    model.fit(
        X_train,
        y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    y_pred = model.predict(X_test)
    rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
    cv_scores = cross_val_score(model, X, y, cv=5, scoring="neg_mean_squared_error")
    cv_rmse = float(np.sqrt(-cv_scores.mean()))

    # Feature importance
    importance = dict(zip(FEATURE_COLUMNS, [float(v) for v in model.feature_importances_]))

    # Save model
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    logger.info(f"Model saved to {MODEL_PATH}")

    metrics = {
        "rmse": round(rmse, 4),
        "cv_rmse": round(cv_rmse, 4),
        "feature_importance": importance,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "model_path": str(MODEL_PATH),
    }

    logger.info(f"Training complete — RMSE: {rmse:.4f}, CV RMSE: {cv_rmse:.4f}")
    return metrics


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = train_model()
    print("Training results:", result)
