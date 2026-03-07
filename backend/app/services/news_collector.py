"""News Collector — Google News RSS + keyword-based litigation detection.

Free, unlimited, no API key required. Primary news source when SerpAPI/NewsAPI
are rate-limited or unavailable.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime
from typing import Any
from urllib.parse import quote_plus

import feedparser
import httpx

logger = logging.getLogger(__name__)

# ── Litigation / risk keyword sets ────────────────────────
LITIGATION_KEYWORDS = frozenset([
    "lawsuit", "litigation", "court", "tribunal", "sued", "suing",
    "fraud", "scam", "investigation", "probe", "raid", "arrest",
    "penalty", "fine", "violation", "non-compliance", "default",
    "insolvency", "nclt", "bankruptcy", "winding up", "liquidation",
    "sebi order", "rbi action", "ed raid", "cbi", "enforcement directorate",
    "money laundering", "tax evasion", "contempt",
])

NEGATIVE_KEYWORDS = frozenset([
    "loss", "decline", "fall", "drop", "crash", "slump", "downturn",
    "downgrade", "warning", "concern", "risk", "layoff", "retrench",
    "shut", "closure", "suspend", "debt", "default", "negative",
    "worst", "crisis", "stress", "npa", "bad loan", "write-off",
])

POSITIVE_KEYWORDS = frozenset([
    "profit", "growth", "rise", "surge", "record", "upgrade", "expand",
    "launch", "milestone", "award", "deal", "acquisition", "invest",
    "dividend", "recovery", "bull", "outperform", "strong", "robust",
    "approve", "green", "positive", "best", "highest",
])


def _classify_sentiment(title: str, snippet: str = "") -> str:
    """Keyword-based sentiment classification."""
    text = f"{title} {snippet}".lower()
    neg = sum(1 for w in NEGATIVE_KEYWORDS if w in text)
    pos = sum(1 for w in POSITIVE_KEYWORDS if w in text)
    if neg > pos:
        return "negative"
    if pos > neg:
        return "positive"
    return "neutral"


def _is_litigation_related(title: str, snippet: str = "") -> bool:
    """Check if an article relates to litigation / legal issues."""
    text = f"{title} {snippet}".lower()
    return any(kw in text for kw in LITIGATION_KEYWORDS)


class NewsCollector:
    """Multi-source news collector: Google News RSS (primary), free web search."""

    # Google News RSS — no API key, no rate limit
    GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    async def fetch_google_news(
        self, query: str, max_results: int = 15
    ) -> list[dict[str, Any]]:
        """Fetch news from Google News RSS feed (free, unlimited)."""
        encoded = quote_plus(query)
        url = self.GOOGLE_NEWS_RSS.format(query=encoded)

        try:
            feed = await asyncio.to_thread(feedparser.parse, url)
        except Exception as e:
            logger.warning("Google News RSS parse failed: %s", e)
            return []

        articles: list[dict[str, Any]] = []
        for entry in feed.entries[:max_results]:
            title = entry.get("title", "")
            snippet = entry.get("summary", "")
            # Clean HTML tags from summary
            snippet = re.sub(r"<[^>]+>", "", snippet).strip()

            pub_date = entry.get("published", "")

            sentiment = _classify_sentiment(title, snippet)

            articles.append({
                "title": title,
                "source": entry.get("source", {}).get("title", "Google News")
                    if isinstance(entry.get("source"), dict)
                    else "Google News",
                "url": entry.get("link", ""),
                "snippet": snippet[:500],
                "published_at": pub_date,
                "sentiment": sentiment,
                "data_source": "google_news_rss",
            })

        logger.info("Google News RSS returned %d articles for '%s'", len(articles), query)
        return articles

    async def fetch_company_news(
        self, company_name: str, max_results: int = 15
    ) -> list[dict[str, Any]]:
        """Fetch comprehensive news for a company."""
        # Multiple query variants for broader coverage
        queries = [
            f"{company_name}",
            f"{company_name} India financial",
        ]

        all_articles: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for query in queries:
            articles = await self.fetch_google_news(query, max_results=max_results)
            for art in articles:
                url = art.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_articles.append(art)

        return all_articles

    async def fetch_promoter_news(
        self, promoter_names: list[str], max_results: int = 5
    ) -> list[dict[str, Any]]:
        """Fetch news about company promoters."""
        all_articles: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for name in promoter_names:
            articles = await self.fetch_google_news(
                f"{name} India business", max_results=max_results
            )
            for art in articles:
                url = art.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    art["promoter_name"] = name
                    all_articles.append(art)

        return all_articles

    async def fetch_sector_news(
        self, sector: str, max_results: int = 10
    ) -> list[dict[str, Any]]:
        """Fetch sector/industry news for conditions analysis."""
        queries = [
            f"{sector} industry India outlook",
            f"{sector} sector India regulation",
        ]

        all_articles: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for query in queries:
            articles = await self.fetch_google_news(query, max_results=max_results)
            for art in articles:
                url = art.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    art["sector_query"] = True
                    all_articles.append(art)

        return all_articles

    def detect_litigation_from_news(
        self, articles: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Detect litigation/legal risk indicators from news articles."""
        litigation_cases: list[dict[str, Any]] = []

        for art in articles:
            title = art.get("title", "")
            snippet = art.get("snippet", "")

            if _is_litigation_related(title, snippet):
                # Classify case type
                case_type = self._classify_case_type(title, snippet)
                risk_impact = self._assess_risk_impact(title, snippet)

                litigation_cases.append({
                    "case_type": case_type,
                    "summary": f"{title}. {snippet}"[:300],
                    "source_url": art.get("url"),
                    "risk_impact": risk_impact,
                    "source": art.get("source", "News"),
                    "detected_from": "news_analysis",
                })

        logger.info("Detected %d litigation indicators from %d news articles",
                     len(litigation_cases), len(articles))
        return litigation_cases

    @staticmethod
    def _classify_case_type(title: str, snippet: str) -> str:
        """Classify the type of legal case from text."""
        text = f"{title} {snippet}".lower()
        if any(kw in text for kw in ["tax", "income tax", "gst", "customs", "excise"]):
            return "tax"
        if any(kw in text for kw in ["fraud", "scam", "cheating", "money laundering"]):
            return "fraud"
        if any(kw in text for kw in ["labor", "labour", "employment", "esic", "wage"]):
            return "labour"
        if any(kw in text for kw in ["environment", "pollution", "ngt", "green tribunal"]):
            return "environmental"
        if any(kw in text for kw in ["insolvency", "nclt", "bankruptcy", "winding"]):
            return "insolvency"
        if any(kw in text for kw in ["sebi", "securities", "insider trading"]):
            return "regulatory"
        return "civil"

    @staticmethod
    def _assess_risk_impact(title: str, snippet: str) -> str:
        """Assess risk severity from text."""
        text = f"{title} {snippet}".lower()
        if any(kw in text for kw in ["insolvency", "bankruptcy", "fraud", "arrest",
                                      "money laundering", "ed raid"]):
            return "critical"
        if any(kw in text for kw in ["crore", "billion", "penalty", "fine",
                                      "investigation", "probe"]):
            return "high"
        if any(kw in text for kw in ["dispute", "appeal", "notice", "warning"]):
            return "medium"
        return "low"

    async def full_research(
        self,
        company_name: str,
        promoter_names: list[str] | None = None,
        sector: str = "other",
    ) -> dict[str, Any]:
        """Run complete research pipeline: company + promoter + sector news + litigation detection."""
        # Fetch all news in parallel-safe manner
        company_news = await self.fetch_company_news(company_name)
        promoter_news = await self.fetch_promoter_news(promoter_names or [])
        sector_news = await self.fetch_sector_news(sector)

        # Detect litigation from all news articles
        all_news = company_news + promoter_news
        litigation = self.detect_litigation_from_news(all_news)

        # Compute sentiment stats
        sentiments = [a.get("sentiment", "neutral") for a in company_news]
        neg_count = sum(1 for s in sentiments if s == "negative")
        pos_count = sum(1 for s in sentiments if s == "positive")

        if neg_count > pos_count:
            overall_sentiment = "negative"
        elif pos_count > neg_count:
            overall_sentiment = "positive"
        else:
            overall_sentiment = "neutral"

        return {
            "company_news": company_news,
            "promoter_news": promoter_news,
            "sector_news": sector_news,
            "litigation": litigation,
            "overall_sentiment": overall_sentiment,
            "news_count": len(company_news),
            "litigation_count": len(litigation),
            "negative_news_count": neg_count,
            "positive_news_count": pos_count,
            "data_source": "google_news_rss",
        }
