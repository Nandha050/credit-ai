"""Research Engine — OpenRouter (primary) + Gemini fallback for company research.

Covers: news, fraud allegations, regulatory penalties, lawsuits, insolvency,
and Indian regulatory context (RBI, SEBI, MCA, NCLT, CIBIL).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Primary: OpenRouter ──
try:
    from openai import AsyncOpenAI
    OPENROUTER_AVAILABLE = bool(settings.OPENROUTER_API_KEY)
except ImportError:
    OPENROUTER_AVAILABLE = False

# ── Fallback: Google Gemini ──
try:
    import google.generativeai as genai
    if settings.GEMINI_API_KEY:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        GEMINI_AVAILABLE = True
    else:
        GEMINI_AVAILABLE = False
except ImportError:
    GEMINI_AVAILABLE = False

LLM_AVAILABLE = OPENROUTER_AVAILABLE or GEMINI_AVAILABLE


def _strip_json_fences(text: str) -> str:
    """Remove markdown code fences from LLM output."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?\s*```$", "", text)
    return text.strip()


NEWS_RESEARCH_PROMPT = """You are an expert credit research analyst at a major Indian bank.
Conduct thorough research on the company: "{company_name}" (Sector: {sector}).
{promoter_context}

Generate a realistic and comprehensive research report covering:

1. **Recent News** (last 12 months): Key developments, expansions, partnerships, acquisitions
2. **Fraud Allegations**: Any fraud cases, money laundering, shell company links
3. **Regulatory Penalties**: RBI penalties, SEBI actions, GST evasion notices, MCA non-compliance
4. **Lawsuits & Litigation**: Active court cases in NCLT, High Courts, Supreme Court, Consumer forums
5. **Insolvency Proceedings**: Any NCLT/IBC proceedings, corporate restructuring
6. **Credit Rating Changes**: Recent rating upgrades/downgrades by CRISIL/ICRA/CARE/India Ratings
7. **Management Issues**: Key management changes, promoter pledging, related party transactions
8. **Environmental/Social Issues**: NGT orders, labour disputes, ESG concerns

For each finding, provide:
- Title/headline
- Source (newspaper/regulatory body name)
- Date (approximate, within last 12 months)
- Brief summary (2-3 sentences)
- Sentiment: positive / negative / neutral
- Risk impact: low / medium / high / critical

Return a JSON object:
{{
  "news_articles": [
    {{
      "title": "string",
      "source": "string (e.g., Economic Times, BSE Filing, RBI Circular)",
      "url": "string (plausible URL)",
      "snippet": "string (2-3 sentence summary)",
      "published_at": "string (ISO date)",
      "sentiment": "positive / negative / neutral",
      "sentiment_score": "float -1.0 to 1.0",
      "relevance_score": "float 0.0 to 1.0",
      "category": "news / fraud / regulatory / lawsuit / insolvency / rating / management / esg"
    }}
  ],
  "litigation_cases": [
    {{
      "case_number": "string or null",
      "court": "string (NCLT / High Court / Supreme Court / Consumer Forum / SAT)",
      "case_type": "civil / criminal / tax / fraud / insolvency / labour / environmental",
      "parties": "string",
      "summary": "string",
      "risk_impact": "low / medium / high / critical",
      "status": "active / disposed / pending / unknown",
      "source_url": "string"
    }}
  ],
  "overall_sentiment": "positive / negative / neutral / mixed",
  "key_risks": ["list of top risk factors"],
  "key_positives": ["list of positive factors"],
  "research_confidence": "high / medium / low"
}}

IMPORTANT: Base your research on real-world knowledge about this company and its sector.
If you have limited knowledge about this specific company, clearly indicate lower confidence
and provide sector-level insights instead. Generate at least 5-8 news items and 2-4 litigation items.

Return ONLY valid JSON."""


REGULATORY_RESEARCH_PROMPT = """You are an Indian regulatory compliance expert.
Research regulatory status for: "{company_name}" in sector: "{sector}".

Check for:
1. **RBI Actions**: Penalties, circulars affecting the company/sector, NPA classification
2. **SEBI Actions**: Market manipulation, insider trading, listing compliance
3. **MCA Filings**: AOC-4/MGT-7 compliance, charge registrations, director disqualifications
4. **GST Compliance**: Show cause notices, demand orders, non-filing patterns
5. **Income Tax**: Transfer pricing issues, search and seizure, demand notices
6. **CIBIL/Credit Bureau**: Willful defaulter classification, SMA-1/SMA-2 classification
7. **eCourts/NCLT**: Corporate insolvency resolution process, winding up petitions
8. **Sector-specific**: FEMA compliance, RBI guidelines for NBFCs, IRDAI for insurance, etc.

Return JSON:
{{
  "rbi_data": {{
    "status": "analyzed",
    "company_actions": [{{"title": "", "snippet": "", "url": ""}}],
    "sector_regulatory_updates": [{{"title": "", "snippet": "", "url": ""}}],
    "penalty_found": false,
    "npa_classification": "standard / SMA-0 / SMA-1 / SMA-2 / NPA / null"
  }},
  "mca_data": {{
    "status": "analyzed",
    "results": [{{"title": "", "snippet": "", "url": ""}}],
    "charges_found": 0,
    "director_disqualifications": 0,
    "filing_defaults": 0,
    "risk_flags": []
  }},
  "ecourts_data": {{
    "status": "analyzed",
    "cases": [{{"title": "", "snippet": "", "court": ""}}],
    "total_found": 0,
    "nclt_cases": 0,
    "high_impact_cases": 0,
    "risk_summary": ""
  }},
  "cibil_data": {{
    "status": "analyzed",
    "indicators": [{{"title": "", "snippet": "", "is_negative": false, "credit_rating": ""}}],
    "negative_indicators": 0,
    "ratings_found": [],
    "risk_flag": false,
    "willful_defaulter": false
  }}
}}

Return ONLY valid JSON."""


SECTOR_ANALYSIS_PROMPT = """You are an Indian macro-economic and sector analyst.
Provide a comprehensive sector risk analysis for: "{sector}"

Cover:
1. Current sector health and growth outlook (India-specific)
2. Key regulatory changes affecting this sector
3. Recent policy announcements (Union Budget, RBI policy, etc.)
4. Cyclicality and vulnerability to economic cycles
5. Competitive dynamics and market structure
6. Credit risk trends in this sector
7. Recent NPAs and defaults in the sector

Return JSON:
{{
  "sector": "{sector}",
  "base_risk": "float 0.0 to 1.0",
  "adjusted_risk": "float 0.0 to 1.0",
  "growth_outlook": "high / moderate / low / declining",
  "is_cyclical": "boolean",
  "risk_label": "low / medium / high / critical",
  "news_sentiment": {{
    "sentiment": "positive / negative / neutral",
    "article_count": 5,
    "headlines": ["list of 5 recent sector headlines"],
    "positive_signals": 0,
    "negative_signals": 0
  }},
  "key_risks": ["list of sector-specific risks"],
  "regulatory_outlook": "stable / tightening / easing",
  "npa_trend": "improving / stable / worsening",
  "analysis_summary": "2-3 paragraph detailed analysis"
}}

Return ONLY valid JSON."""


class OpenAIResearchEngine:
    """AI-powered research engine using OpenRouter (Grok) with Gemini fallback."""

    def __init__(self):
        self._client = None
        self._gemini = None
        if OPENROUTER_AVAILABLE:
            self._client = AsyncOpenAI(
                api_key=settings.OPENROUTER_API_KEY,
                base_url=settings.OPENROUTER_BASE_URL,
            )
        if GEMINI_AVAILABLE:
            self._gemini = genai.GenerativeModel(settings.MODEL_FALLBACK)

    async def _llm_call(self, system: str, prompt: str, max_tokens: int = 2000, temperature: float = 0.3) -> str:
        """Try OpenRouter, fall back to Gemini with retry on 429."""
        # ── Primary: OpenRouter ──
        if self._client:
            try:
                response = await self._client.chat.completions.create(
                    model=settings.MODEL_RESEARCH,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"OpenRouter research failed ({e}), trying Gemini fallback...")

        # ── Fallback: Gemini with retry ──
        if self._gemini:
            full_prompt = system + "\n\n" + prompt
            for attempt in range(3):
                try:
                    response = await asyncio.to_thread(
                        self._gemini.generate_content,
                        full_prompt,
                        generation_config=genai.types.GenerationConfig(
                            temperature=temperature,
                            max_output_tokens=max_tokens,
                        ),
                    )
                    return response.text
                except Exception as e:
                    if "429" in str(e) and attempt < 2:
                        wait = (attempt + 1) * 3
                        logger.warning(f"Gemini 429 rate limit, retrying in {wait}s (attempt {attempt + 1}/3)")
                        await asyncio.sleep(wait)
                        continue
                    raise

        raise RuntimeError("No LLM available for research")

    async def research_company(
        self,
        company_name: str,
        sector: str = "other",
        promoters: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run comprehensive company research."""
        if not self._client and not self._gemini:
            logger.warning("No LLM available — returning empty research")
            return self._empty_research()

        promoter_context = ""
        if promoters:
            promoter_context = f"Key promoters/directors: {', '.join(promoters)}"

        prompt = NEWS_RESEARCH_PROMPT.replace(
            "{company_name}", company_name
        ).replace(
            "{sector}", sector
        ).replace(
            "{promoter_context}", promoter_context
        )

        try:
            content = await self._llm_call(
                "You are a senior credit research analyst. Provide thorough, factual research. Return valid JSON only.",
                prompt,
            )
            content = _strip_json_fences(content)
            return json.loads(content)
        except Exception as e:
            logger.error(f"Company research failed: {e}")
            return self._empty_research()

    async def research_regulatory(
        self,
        company_name: str,
        sector: str = "other",
    ) -> dict[str, Any]:
        """Research regulatory status."""
        if not self._client and not self._gemini:
            return self._empty_regulatory()

        prompt = REGULATORY_RESEARCH_PROMPT.replace(
            "{company_name}", company_name
        ).replace(
            "{sector}", sector
        )

        try:
            content = await self._llm_call(
                "You are an Indian regulatory compliance expert. Return valid JSON only.",
                prompt,
                temperature=0.2,
            )
            content = _strip_json_fences(content)
            return json.loads(content)
        except Exception as e:
            logger.error(f"Regulatory research failed: {e}")
            return self._empty_regulatory()

    async def analyze_sector(self, sector: str) -> dict[str, Any]:
        """Sector risk analysis."""
        if not self._client and not self._gemini:
            from app.services.sector_risk_analyzer import SectorRiskAnalyzer
            analyzer = SectorRiskAnalyzer()
            profile = analyzer.get_sector_profile(sector)
            return {
                "sector": sector,
                "base_risk": profile["base_risk"],
                "adjusted_risk": profile["base_risk"],
                "growth_outlook": profile["growth"],
                "is_cyclical": profile["cyclical"],
                "risk_label": "high" if profile["base_risk"] > 0.5 else "medium",
                "news_sentiment": {"sentiment": "neutral", "article_count": 0, "headlines": []},
            }

        prompt = SECTOR_ANALYSIS_PROMPT.replace("{sector}", sector)

        try:
            content = await self._llm_call(
                "You are an Indian macro-economic analyst. Return valid JSON only.",
                prompt,
                max_tokens=1500,
                temperature=0.2,
            )
            content = _strip_json_fences(content)
            return json.loads(content)
        except Exception as e:
            logger.error(f"Sector analysis failed: {e}")
            from app.services.sector_risk_analyzer import SectorRiskAnalyzer
            return (await SectorRiskAnalyzer().analyze(sector))

    @staticmethod
    def _empty_research() -> dict[str, Any]:
        return {
            "news_articles": [],
            "litigation_cases": [],
            "overall_sentiment": "neutral",
            "key_risks": [],
            "key_positives": [],
            "research_confidence": "low",
        }

    @staticmethod
    def _empty_regulatory() -> dict[str, Any]:
        return {
            "rbi_data": {"status": "unavailable", "company_actions": [], "sector_regulatory_updates": [], "penalty_found": False},
            "mca_data": {"status": "unavailable", "results": [], "charges_found": 0, "director_disqualifications": 0, "filing_defaults": 0, "risk_flags": []},
            "ecourts_data": {"status": "unavailable", "cases": [], "total_found": 0, "nclt_cases": 0, "high_impact_cases": 0, "risk_summary": "Regulatory data unavailable."},
            "cibil_data": {"status": "unavailable", "indicators": [], "negative_indicators": 0, "ratings_found": [], "risk_flag": False},
        }
