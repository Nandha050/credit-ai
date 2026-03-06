"""News Crawler — fetches relevant news for a company and its promoters."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class NewsCrawler:
    """Fetch news from SerpAPI and NewsAPI for company / promoter research."""

    def __init__(self):
        self.serp_key = settings.SERPAPI_KEY
        self.news_key = settings.NEWSAPI_KEY

    async def search_serp(self, query: str, num_results: int = 10) -> list[dict[str, Any]]:
        """Search Google News via SerpAPI."""
        if not self.serp_key:
            logger.warning("SERPAPI_KEY not configured — skipping SerpAPI search.")
            return []

        params = {
            "engine": "google_news",
            "q": query,
            "api_key": self.serp_key,
            "num": num_results,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get("https://serpapi.com/search", params=params)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                logger.warning(f"SerpAPI request failed: {e}")
                return []

        articles: list[dict[str, Any]] = []
        for item in data.get("news_results", []):
            articles.append({
                "title": item.get("title"),
                "source": item.get("source", {}).get("name"),
                "url": item.get("link"),
                "snippet": item.get("snippet"),
                "published_at": item.get("date"),
            })
        return articles

    async def search_newsapi(self, query: str, days_back: int = 90) -> list[dict[str, Any]]:
        """Search via NewsAPI."""
        if not self.news_key:
            logger.warning("NEWSAPI_KEY not configured — skipping NewsAPI search.")
            return []

        from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
        params = {
            "q": query,
            "from": from_date,
            "sortBy": "relevancy",
            "language": "en",
            "pageSize": 20,
            "apiKey": self.news_key,
        }
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get("https://newsapi.org/v2/everything", params=params)
                resp.raise_for_status()
                data = resp.json()
            except Exception as e:
                logger.warning(f"NewsAPI request failed: {e}")
                return []

        articles: list[dict[str, Any]] = []
        for item in data.get("articles", []):
            articles.append({
                "title": item.get("title"),
                "source": item.get("source", {}).get("name"),
                "url": item.get("url"),
                "snippet": item.get("description"),
                "published_at": item.get("publishedAt"),
            })
        return articles

    async def fetch_all(self, company_name: str, promoters: list[str] | None = None) -> list[dict[str, Any]]:
        """Aggregate news from all sources."""
        queries = [company_name]
        if promoters:
            queries.extend(promoters)

        all_articles: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for q in queries:
            for fetcher in [self.search_serp, self.search_newsapi]:
                try:
                    results = await fetcher(q)
                    for art in results:
                        url = art.get("url", "")
                        if url and url not in seen_urls:
                            seen_urls.add(url)
                            art["query"] = q
                            all_articles.append(art)
                except Exception as e:
                    logger.error(f"News fetch error ({fetcher.__name__}) for '{q}': {e}")

        return all_articles
