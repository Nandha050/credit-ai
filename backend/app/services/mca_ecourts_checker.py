"""MCA & e-Courts Checker — Indian regulatory filing and legal dispute research.

Searches:
  1. MCA (Ministry of Corporate Affairs) filings — director details, charges, annual returns
  2. e-Courts portal — active cases, tribunals (NCLT, SAT, NCLAT)
  3. RBI circulars / regulatory actions
  4. SEBI actions (for listed entities)
  5. CIBIL Commercial / credit bureau indicators
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class MCAChecker:
    """Search MCA filings and Indian regulatory databases."""

    async def search_mca_filings(self, company_name: str, cin: str | None = None) -> dict[str, Any]:
        """Search for MCA filing information via web search.

        Looks for:
        - Company master data
        - Director details and disqualifications
        - Charge registrations (secured loans from other banks)
        - Annual return filing status
        """
        if not settings.SERPAPI_KEY:
            logger.warning("SERPAPI_KEY not set — MCA search unavailable.")
            return {"status": "api_key_missing", "results": []}

        queries = []
        if cin:
            queries.append(f"MCA {cin} company details director charges")
        queries.append(f'site:mca.gov.in "{company_name}"')
        queries.append(f'"{company_name}" MCA filing charges director disqualification')

        results: list[dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=30) as client:
            for query in queries:
                try:
                    resp = await client.get(
                        "https://serpapi.com/search",
                        params={
                            "engine": "google",
                            "q": query,
                            "api_key": settings.SERPAPI_KEY,
                            "num": 5,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()

                    for item in data.get("organic_results", []):
                        results.append({
                            "title": item.get("title"),
                            "snippet": item.get("snippet"),
                            "url": item.get("link"),
                            "type": self._classify_mca_result(item.get("title", ""), item.get("snippet", "")),
                        })
                except Exception as e:
                    logger.error(f"MCA search error for '{query}': {e}")

        # Deduplicate by URL
        seen = set()
        unique = []
        for r in results:
            url = r.get("url", "")
            if url not in seen:
                seen.add(url)
                unique.append(r)

        # Analyze findings
        charges = [r for r in unique if r["type"] == "charge_registration"]
        disqualifications = [r for r in unique if r["type"] == "director_disqualification"]
        filing_defaults = [r for r in unique if r["type"] == "filing_default"]

        return {
            "status": "analyzed",
            "results": unique[:15],
            "charges_found": len(charges),
            "director_disqualifications": len(disqualifications),
            "filing_defaults": len(filing_defaults),
            "risk_flags": self._assess_mca_risk(charges, disqualifications, filing_defaults),
        }

    @staticmethod
    def _classify_mca_result(title: str, snippet: str) -> str:
        combined = (title + " " + snippet).lower()
        if any(kw in combined for kw in ["charge", "secured", "mortgage", "hypothecation"]):
            return "charge_registration"
        if any(kw in combined for kw in ["disqualif", "debar", "struck off"]):
            return "director_disqualification"
        if any(kw in combined for kw in ["default", "non-filing", "non filing", "overdue"]):
            return "filing_default"
        if any(kw in combined for kw in ["director", "din"]):
            return "director_info"
        return "general"

    @staticmethod
    def _assess_mca_risk(charges: list, disqualifications: list, defaults: list) -> list[str]:
        flags = []
        if len(charges) > 3:
            flags.append(f"{len(charges)} charge registrations found — high existing secured debt from other lenders.")
        if disqualifications:
            flags.append(f"Director disqualification found — serious governance risk.")
        if defaults:
            flags.append(f"MCA filing defaults detected — regulatory compliance risk.")
        return flags


class ECourtsChecker:
    """Search Indian e-Courts and tribunal databases."""

    async def search_ecourts(self, company_name: str, promoters: list[str] | None = None) -> dict[str, Any]:
        """Search for active court cases via web search.

        Covers: Civil courts, NCLT (Company Tribunal), NCLAT, SAT,
        High Courts, Supreme Court, Consumer Forums, DRT.
        """
        if not settings.SERPAPI_KEY:
            return {"status": "api_key_missing", "cases": []}

        entities = [company_name]
        if promoters:
            entities.extend(promoters)

        cases: list[dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=30) as client:
            for entity in entities:
                searches = [
                    f'"{entity}" site:ecourts.gov.in OR site:nclt.gov.in OR site:nclat.nic.in',
                    f'"{entity}" NCLT OR DRT OR SAT OR tribunal OR insolvency',
                    f'"{entity}" court case judgment order India',
                ]

                for query in searches:
                    try:
                        resp = await client.get(
                            "https://serpapi.com/search",
                            params={
                                "engine": "google",
                                "q": query,
                                "api_key": settings.SERPAPI_KEY,
                                "num": 5,
                            },
                        )
                        resp.raise_for_status()
                        data = resp.json()

                        for item in data.get("organic_results", []):
                            case_info = {
                                "entity": entity,
                                "title": item.get("title"),
                                "snippet": item.get("snippet"),
                                "url": item.get("link"),
                                "court_type": self._detect_court(item.get("title", ""), item.get("link", "")),
                                "case_category": self._categorize_case(item.get("snippet", "")),
                                "risk_impact": self._assess_case_impact(item.get("snippet", "")),
                            }
                            cases.append(case_info)
                    except Exception as e:
                        logger.error(f"e-Courts search error for '{entity}': {e}")

        # Deduplicate
        seen = set()
        unique = []
        for c in cases:
            key = c.get("url", "") or c.get("title", "")
            if key not in seen:
                seen.add(key)
                unique.append(c)

        # Categorize severity
        nclt_cases = [c for c in unique if c["court_type"] == "NCLT"]
        high_impact = [c for c in unique if c["risk_impact"] in ("critical", "high")]

        return {
            "status": "analyzed",
            "cases": unique[:20],
            "total_found": len(unique),
            "nclt_cases": len(nclt_cases),
            "high_impact_cases": len(high_impact),
            "risk_summary": self._summarize_risk(unique),
        }

    @staticmethod
    def _detect_court(title: str, url: str) -> str:
        combined = (title + " " + url).lower()
        if "nclt" in combined or "company tribunal" in combined:
            return "NCLT"
        if "nclat" in combined:
            return "NCLAT"
        if "supreme" in combined:
            return "Supreme Court"
        if "high court" in combined:
            return "High Court"
        if "drt" in combined or "debt recovery" in combined:
            return "DRT"
        if "sat" in combined or "securities appellate" in combined:
            return "SAT"
        if "consumer" in combined:
            return "Consumer Forum"
        if "ecourts" in combined:
            return "District Court"
        return "Other"

    @staticmethod
    def _categorize_case(snippet: str) -> str:
        s = snippet.lower()
        if any(kw in s for kw in ["insolvency", "cirp", "liquidation", "nclt"]):
            return "insolvency"
        if any(kw in s for kw in ["fraud", "cheating", "forgery", "embezzlement"]):
            return "fraud"
        if any(kw in s for kw in ["tax", "gst", "income tax", "customs"]):
            return "tax"
        if any(kw in s for kw in ["labour", "labor", "employment", "factory act"]):
            return "labour"
        if any(kw in s for kw in ["environment", "pollution", "ngt"]):
            return "environmental"
        if any(kw in s for kw in ["recovery", "npa", "default", "wilful"]):
            return "recovery"
        return "civil"

    @staticmethod
    def _assess_case_impact(snippet: str) -> str:
        s = snippet.lower()
        if any(kw in s for kw in ["insolvency", "liquidation", "wilful default", "fraud"]):
            return "critical"
        if any(kw in s for kw in ["crore", "billion", "npa", "nclt"]):
            return "high"
        if any(kw in s for kw in ["recovery", "penalty", "dispute"]):
            return "medium"
        return "low"

    @staticmethod
    def _summarize_risk(cases: list[dict]) -> str:
        if not cases:
            return "No court cases found in public records."
        critical = sum(1 for c in cases if c["risk_impact"] == "critical")
        high = sum(1 for c in cases if c["risk_impact"] == "high")
        if critical > 0:
            return f"CRITICAL: {critical} critical legal case(s) found including potential insolvency/fraud proceedings."
        if high > 0:
            return f"HIGH RISK: {high} high-impact legal case(s) found requiring detailed review."
        return f"{len(cases)} case(s) found — mostly low-impact civil matters."


class RegulatoryChecker:
    """Search RBI, SEBI, and other regulatory actions."""

    async def check_rbi_actions(self, company_name: str, sector: str) -> dict[str, Any]:
        """Search for RBI regulatory actions and sector-specific circulars."""
        if not settings.SERPAPI_KEY:
            return {"status": "api_key_missing", "actions": []}

        queries = [
            f'"{company_name}" RBI penalty OR action OR circular',
            f'RBI circular {sector} regulation 2024 2025',
        ]

        actions: list[dict[str, Any]] = []
        sector_updates: list[dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=30) as client:
            for i, query in enumerate(queries):
                try:
                    resp = await client.get(
                        "https://serpapi.com/search",
                        params={
                            "engine": "google",
                            "q": query,
                            "api_key": settings.SERPAPI_KEY,
                            "num": 5,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()

                    for item in data.get("organic_results", []):
                        entry = {
                            "title": item.get("title"),
                            "snippet": item.get("snippet"),
                            "url": item.get("link"),
                        }
                        if i == 0:
                            actions.append(entry)
                        else:
                            sector_updates.append(entry)
                except Exception as e:
                    logger.error(f"RBI search error: {e}")

        return {
            "status": "analyzed",
            "company_actions": actions,
            "sector_regulatory_updates": sector_updates,
            "penalty_found": any("penalty" in (a.get("snippet") or "").lower() for a in actions),
        }

    async def check_cibil_indicators(self, company_name: str) -> dict[str, Any]:
        """Search for CIBIL/credit bureau related information.

        Note: Actual CIBIL API requires paid access. This performs web-based
        secondary research for credit history indicators.
        """
        if not settings.SERPAPI_KEY:
            return {"status": "api_key_missing", "indicators": []}

        query = f'"{company_name}" CIBIL OR "credit rating" OR "credit score" OR NPA OR "wilful defaulter" OR CRISIL OR ICRA OR CARE'

        indicators: list[dict[str, Any]] = []

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    "https://serpapi.com/search",
                    params={
                        "engine": "google",
                        "q": query,
                        "api_key": settings.SERPAPI_KEY,
                        "num": 10,
                    },
                )
                resp.raise_for_status()
                data = resp.json()

                for item in data.get("organic_results", []):
                    snippet = (item.get("snippet") or "").lower()
                    indicator = {
                        "title": item.get("title"),
                        "snippet": item.get("snippet"),
                        "url": item.get("link"),
                        "is_negative": any(kw in snippet for kw in [
                            "npa", "default", "wilful", "downgrade", "negative outlook",
                            "reject", "poor", "below average"
                        ]),
                        "credit_rating": self._extract_rating(item.get("snippet") or ""),
                    }
                    indicators.append(indicator)
        except Exception as e:
            logger.error(f"CIBIL indicator search error: {e}")

        negative_count = sum(1 for i in indicators if i["is_negative"])

        return {
            "status": "analyzed",
            "indicators": indicators[:10],
            "negative_indicators": negative_count,
            "ratings_found": [i["credit_rating"] for i in indicators if i["credit_rating"]],
            "risk_flag": negative_count > 0,
        }

    @staticmethod
    def _extract_rating(text: str) -> str | None:
        """Extract credit rating from text (CRISIL, ICRA, CARE, etc.)."""
        import re
        patterns = [
            r"(CRISIL\s+[A-D]{1,3}[+-]?)",
            r"(ICRA\s+[A-D]{1,3}[+-]?)",
            r"(CARE\s+[A-D]{1,3}[+-]?)",
            r"([A-D]{1,3}[+-]?\s*(?:stable|negative|positive))",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
