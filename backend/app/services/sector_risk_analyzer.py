"""Sector Risk Analyzer — evaluates macro-sector and industry risk factors."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Default sector risk profiles
SECTOR_PROFILES: dict[str, dict[str, Any]] = {
    "information_technology": {"base_risk": 0.2, "growth": "high", "cyclical": False},
    "banking_financial": {"base_risk": 0.35, "growth": "moderate", "cyclical": True},
    "manufacturing": {"base_risk": 0.4, "growth": "moderate", "cyclical": True},
    "real_estate": {"base_risk": 0.55, "growth": "moderate", "cyclical": True},
    "infrastructure": {"base_risk": 0.45, "growth": "moderate", "cyclical": True},
    "pharma_healthcare": {"base_risk": 0.25, "growth": "high", "cyclical": False},
    "retail_fmcg": {"base_risk": 0.3, "growth": "moderate", "cyclical": False},
    "energy_oil_gas": {"base_risk": 0.5, "growth": "low", "cyclical": True},
    "agriculture": {"base_risk": 0.5, "growth": "low", "cyclical": True},
    "telecom": {"base_risk": 0.35, "growth": "moderate", "cyclical": False},
    "other": {"base_risk": 0.4, "growth": "moderate", "cyclical": False},
}


class SectorRiskAnalyzer:
    """Analyze macro-sector risk and industry outlook."""

    def get_sector_profile(self, sector: str) -> dict[str, Any]:
        """Look up sector risk profile."""
        key = sector.lower().replace(" ", "_").replace("&", "_").replace("/", "_")
        return SECTOR_PROFILES.get(key, SECTOR_PROFILES["other"])

    async def fetch_sector_news_sentiment(self, sector: str) -> dict[str, Any]:
        """Fetch recent news about the sector and compute basic sentiment."""
        try:
            from app.services.news_crawler import NewsCrawler

            crawler = NewsCrawler()
            articles = await crawler.search_newsapi(f"{sector} industry India outlook", days_back=30)
        except Exception:
            articles = []

        if not articles:
            return {"sentiment": "neutral", "article_count": 0, "headlines": []}

        # Simple keyword-based sentiment (placeholder for NLP)
        positive_kw = {"growth", "boom", "recovery", "profit", "surge", "expansion", "bullish"}
        negative_kw = {"decline", "crash", "loss", "downturn", "risk", "recession", "bearish", "default"}

        pos = neg = 0
        headlines: list[str] = []
        for art in articles[:10]:
            title = (art.get("title") or "").lower()
            headlines.append(art.get("title", ""))
            pos += sum(1 for kw in positive_kw if kw in title)
            neg += sum(1 for kw in negative_kw if kw in title)

        if pos > neg:
            sentiment = "positive"
        elif neg > pos:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        return {
            "sentiment": sentiment,
            "positive_signals": pos,
            "negative_signals": neg,
            "article_count": len(articles),
            "headlines": headlines[:5],
        }

    async def analyze(self, sector: str) -> dict[str, Any]:
        """Full sector risk analysis."""
        profile = self.get_sector_profile(sector)
        news_sentiment = await self.fetch_sector_news_sentiment(sector)

        # Adjust base risk based on news sentiment
        adjustment = 0.0
        if news_sentiment["sentiment"] == "negative":
            adjustment = 0.1
        elif news_sentiment["sentiment"] == "positive":
            adjustment = -0.05

        adjusted_risk = max(0, min(1, profile["base_risk"] + adjustment))

        return {
            "sector": sector,
            "base_risk": profile["base_risk"],
            "adjusted_risk": round(adjusted_risk, 3),
            "growth_outlook": profile["growth"],
            "is_cyclical": profile["cyclical"],
            "news_sentiment": news_sentiment,
            "risk_label": "high" if adjusted_risk > 0.5 else ("medium" if adjusted_risk > 0.3 else "low"),
        }
