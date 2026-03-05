"""API Routes — Research (News, Litigation, Sector)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.news_crawler import NewsCrawler
from app.services.litigation_checker import LitigationChecker
from app.services.sector_risk_analyzer import SectorRiskAnalyzer
from app.services.llm_summarizer import LLMSummarizer

router = APIRouter()


class ResearchRequest(BaseModel):
    company_name: str
    promoters: list[str] = []
    sector: str = "other"


@router.post("/research")
async def run_research(payload: ResearchRequest):
    """Run full research pipeline: news + litigation + sector analysis.

    **Request:**
    ```json
    {
      "company_name": "Acme Corp",
      "promoters": ["John Doe"],
      "sector": "Manufacturing"
    }
    ```

    **Response:**
    ```json
    {
      "news": [ ... ],
      "news_summary": "...",
      "litigation": [ ... ],
      "litigation_summary": "...",
      "sector_risk": { ... }
    }
    ```
    """
    crawler = NewsCrawler()
    litigation_checker = LitigationChecker()
    sector_analyzer = SectorRiskAnalyzer()
    summarizer = LLMSummarizer()

    # Run in parallel-ish (async)
    news = await crawler.fetch_all(payload.company_name, payload.promoters)
    litigation = await litigation_checker.check_company(payload.company_name, payload.promoters)
    sector_risk = await sector_analyzer.analyze(payload.sector)

    # LLM summaries
    news_summary = await summarizer.summarize_news(news, payload.company_name)
    litigation_summary = await summarizer.summarize_litigation(litigation, payload.company_name)

    return {
        "news": news[:20],
        "news_summary": news_summary,
        "litigation": litigation,
        "litigation_summary": litigation_summary,
        "sector_risk": sector_risk,
    }


@router.get("/research/news/{company_name}")
async def search_news(company_name: str):
    """Search news for a specific company."""
    crawler = NewsCrawler()
    articles = await crawler.fetch_all(company_name)
    return {"articles": articles}


@router.get("/research/litigation/{company_name}")
async def search_litigation(company_name: str):
    """Search litigation for a specific company."""
    checker = LitigationChecker()
    cases = await checker.check_company(company_name)
    return {"cases": cases}


@router.get("/research/sector/{sector}")
async def analyze_sector(sector: str):
    """Analyze sector risk."""
    analyzer = SectorRiskAnalyzer()
    result = await analyzer.analyze(sector)
    return result
