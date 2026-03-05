"""Litigation Checker — searches for legal disputes involving the company."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LitigationChecker:
    """Search public sources for litigation and legal disputes."""

    SEARCH_SOURCES = [
        {
            "name": "Google Scholar Legal",
            "engine": "google_scholar",
            "params": {"as_sdt": "4"},  # case law
        },
    ]

    async def search_litigation(self, company_name: str) -> list[dict[str, Any]]:
        """Search for litigation involving the company via SerpAPI."""
        if not settings.SERPAPI_KEY:
            logger.warning("SERPAPI_KEY not set — returning empty litigation results.")
            return []

        results: list[dict[str, Any]] = []
        query = f'"{company_name}" lawsuit OR litigation OR dispute OR tribunal'

        params = {
            "engine": "google",
            "q": query,
            "api_key": settings.SERPAPI_KEY,
            "num": 10,
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get("https://serpapi.com/search", params=params)
                resp.raise_for_status()
                data = resp.json()

            for item in data.get("organic_results", []):
                results.append({
                    "case_number": None,
                    "court": None,
                    "case_type": self._classify_case(item.get("title", "")),
                    "summary": item.get("snippet"),
                    "source_url": item.get("link"),
                    "parties": item.get("title"),
                    "risk_impact": self._assess_impact(item.get("snippet", "")),
                })
        except Exception as e:
            logger.error(f"Litigation search error: {e}")

        return results

    @staticmethod
    def _classify_case(title: str) -> str:
        """Heuristic classification of case type."""
        title_lower = title.lower()
        if any(kw in title_lower for kw in ["tax", "income tax", "gst", "customs"]):
            return "tax"
        if any(kw in title_lower for kw in ["fraud", "scam", "cheating"]):
            return "fraud"
        if any(kw in title_lower for kw in ["labor", "labour", "employment", "esic"]):
            return "labour"
        if any(kw in title_lower for kw in ["environment", "pollution", "ngt"]):
            return "environmental"
        if any(kw in title_lower for kw in ["insolvency", "nclt", "bankruptcy"]):
            return "insolvency"
        return "civil"

    @staticmethod
    def _assess_impact(text: str) -> str:
        """Heuristic risk impact from snippet text."""
        text_lower = text.lower()
        if any(kw in text_lower for kw in ["crore", "billion", "fraud", "insolvency", "bankruptcy"]):
            return "critical"
        if any(kw in text_lower for kw in ["million", "penalty", "fine"]):
            return "high"
        if any(kw in text_lower for kw in ["dispute", "appeal"]):
            return "medium"
        return "low"

    async def check_company(self, company_name: str, promoters: list[str] | None = None) -> list[dict[str, Any]]:
        """Search litigation for company and optionally its promoters."""
        all_results: list[dict[str, Any]] = []

        company_results = await self.search_litigation(company_name)
        all_results.extend(company_results)

        if promoters:
            for name in promoters:
                promoter_results = await self.search_litigation(name)
                for r in promoter_results:
                    r["parties"] = f"Promoter: {name} — {r.get('parties', '')}"
                all_results.extend(promoter_results)

        return all_results
