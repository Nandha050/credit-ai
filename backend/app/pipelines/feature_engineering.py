"""Feature Engineering — transforms raw financial data into ML-ready features.

Includes Indian-specific features:
  - GST mismatch indicator
  - Banking health score
  - Due diligence sentiment score
  - MCA flag count
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Ordered feature list used by the model
FEATURE_COLUMNS: list[str] = [
    "revenue",
    "ebitda",
    "net_profit",
    "total_assets",
    "total_liabilities",
    "equity",
    "current_ratio",
    "debt_equity_ratio",
    "interest_coverage",
    "net_profit_margin",
    "return_on_equity",
    "return_on_assets",
    "revenue_growth",
    "profit_growth",
    "asset_turnover",
    "debt_service_coverage",
    "working_capital_ratio",
    "litigation_count",
    "negative_news_count",
    "sector_risk_score",
    "gst_risk_flag",
    "banking_health_score",
    "dd_sentiment_score",
    "mca_flag_count",
]


def engineer_features(
    financials: dict[str, Any] | list[dict[str, Any]],
    litigation_count: int = 0,
    negative_news_count: int = 0,
    sector_risk_score: float = 0.4,
    gst_risk_flag: float = 0.0,
    banking_health_score: float = 60.0,
    dd_sentiment_score: float = 0.0,
    mca_flag_count: int = 0,
) -> pd.DataFrame:
    """Build a single-row feature DataFrame for prediction.

    Parameters
    ----------
    financials : latest financial record (dict) or list of records (for YoY growth)
    litigation_count : number of active litigation cases
    negative_news_count : number of negative news articles
    sector_risk_score : 0-1 sector adjusted risk
    gst_risk_flag : 0-1 GST risk indicator (1 = critical irregularities)
    banking_health_score : 0-100 banking transaction health
    dd_sentiment_score : -1 to 1, from due diligence notes (-1 = very negative)
    mca_flag_count : number of MCA/regulatory red flags
    """
    if isinstance(financials, list):
        latest = financials[-1] if financials else {}
        prev = financials[-2] if len(financials) >= 2 else {}
    else:
        latest = financials
        prev = {}

    rev = latest.get("revenue") or 0
    prev_rev = prev.get("revenue") or 0
    np_ = latest.get("net_profit") or 0
    prev_np = prev.get("net_profit") or 0
    ta = latest.get("total_assets") or 1
    ca = latest.get("current_assets") or 0
    cl = latest.get("current_liabilities") or 1
    ebitda = latest.get("ebitda") or 0
    ie = latest.get("interest_expense") or 1

    features = {
        "revenue": rev,
        "ebitda": ebitda,
        "net_profit": np_,
        "total_assets": latest.get("total_assets") or 0,
        "total_liabilities": latest.get("total_liabilities") or 0,
        "equity": latest.get("equity") or 0,
        "current_ratio": latest.get("current_ratio") or (ca / cl if cl else 0),
        "debt_equity_ratio": latest.get("debt_equity_ratio") or 0,
        "interest_coverage": latest.get("interest_coverage") or (ebitda / ie if ie else 0),
        "net_profit_margin": latest.get("net_profit_margin") or (np_ / rev if rev else 0),
        "return_on_equity": latest.get("return_on_equity") or 0,
        "return_on_assets": latest.get("return_on_assets") or 0,
        "revenue_growth": (rev - prev_rev) / prev_rev if prev_rev else 0,
        "profit_growth": (np_ - prev_np) / prev_np if prev_np else 0,
        "asset_turnover": rev / ta if ta else 0,
        "debt_service_coverage": ebitda / ie if ie else 0,
        "working_capital_ratio": (ca - cl) / ta if ta else 0,
        "litigation_count": litigation_count,
        "negative_news_count": negative_news_count,
        "sector_risk_score": sector_risk_score,
        "gst_risk_flag": gst_risk_flag,
        "banking_health_score": banking_health_score / 100.0,  # normalize to 0-1
        "dd_sentiment_score": dd_sentiment_score,
        "mca_flag_count": mca_flag_count,
    }

    df = pd.DataFrame([features], columns=FEATURE_COLUMNS)
    # Replace inf / NaN with 0
    df.replace([np.inf, -np.inf], 0, inplace=True)
    df.fillna(0, inplace=True)

    return df
