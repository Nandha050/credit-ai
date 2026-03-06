"""API Routes — Research (News, Litigation, Sector, Regulatory) via OpenAI (MongoDB / Motor)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.models.database import get_db
from app.models.orm import (
    make_news_article, make_litigation_case,
    SentimentEnum, LitigationStatusEnum,
)
from app.services.openai_research import OpenAIResearchEngine
from app.services.llm_summarizer import LLMSummarizer

router = APIRouter()


class ResearchRequest(BaseModel):
    company_name: str
    company_id: str | None = None
    promoters: list[str] = []
    sector: str = "other"


def _map_sentiment(s: str) -> str:
    s = (s or "neutral").lower()
    if s in ("positive", "bullish"):
        return SentimentEnum.positive.value
    if s in ("negative", "bearish"):
        return SentimentEnum.negative.value
    return SentimentEnum.neutral.value


def _map_lit_status(s: str) -> str:
    s = (s or "unknown").lower()
    for member in LitigationStatusEnum:
        if member.value == s:
            return member.value
    return LitigationStatusEnum.unknown.value


@router.post("/research")
async def run_research(payload: ResearchRequest):
    """Run full research pipeline using OpenAI and persist results."""
    db = get_db()
    engine = OpenAIResearchEngine()
    summarizer = LLMSummarizer()

    # Run research
    company_research = await engine.research_company(
        payload.company_name, payload.sector, payload.promoters
    )
    regulatory = await engine.research_regulatory(payload.company_name, payload.sector)
    sector_risk = await engine.analyze_sector(payload.sector)

    news = company_research.get("news_articles", [])
    litigation = company_research.get("litigation_cases", [])

    # LLM summaries
    news_summary = await summarizer.summarize_news(news, payload.company_name)
    litigation_summary = await summarizer.summarize_litigation(litigation, payload.company_name)

    rbi_data = regulatory.get("rbi_data", {})
    mca_data = regulatory.get("mca_data", {})
    ecourts_data = regulatory.get("ecourts_data", {})
    cibil_data = regulatory.get("cibil_data", {})

    # ── Persist to Mongo if company_id provided ──
    if payload.company_id:
        # News articles
        for article in (news or [])[:20]:
            doc = make_news_article(
                company_id=payload.company_id,
                title=article.get("title", "Untitled"),
                source=article.get("source", "Web"),
                url=article.get("url"),
                snippet=article.get("snippet", article.get("summary", "")),
                sentiment=_map_sentiment(article.get("sentiment", "neutral")),
                sentiment_score=article.get("sentiment_score"),
                relevance_score=article.get("relevance_score"),
            )
            await db.news_articles.insert_one(doc)

        # Litigation cases
        for case in (litigation or []):
            doc = make_litigation_case(
                company_id=payload.company_id,
                case_number=case.get("case_number"),
                court=case.get("court"),
                case_type=case.get("case_type", case.get("type")),
                status=_map_lit_status(case.get("status", "unknown")),
                summary=case.get("summary", case.get("description", "")),
                risk_impact=case.get("risk_impact", case.get("severity", "medium")),
                source_url=case.get("source_url", case.get("url")),
            )
            await db.litigation_cases.insert_one(doc)

    return {
        "news": news[:20],
        "news_summary": news_summary,
        "news_count": len(news),
        "litigation": litigation,
        "litigation_count": len(litigation),
        "litigation_summary": litigation_summary,
        "sector_risk": sector_risk,
        "mca_data": mca_data,
        "ecourts_data": ecourts_data,
        "rbi_data": rbi_data,
        "cibil_data": cibil_data,
        "overall_sentiment": company_research.get("overall_sentiment", "neutral"),
        "key_risks": company_research.get("key_risks", []),
        "key_positives": company_research.get("key_positives", []),
        "research_confidence": company_research.get("research_confidence", "medium"),
    }


@router.get("/research/news/{company_name}")
async def search_news(company_name: str):
    """Search news for a specific company."""
    engine = OpenAIResearchEngine()
    result = await engine.research_company(company_name)
    return {"articles": result.get("news_articles", [])}


@router.get("/research/litigation/{company_name}")
async def search_litigation(company_name: str):
    """Search litigation for a specific company."""
    engine = OpenAIResearchEngine()
    result = await engine.research_company(company_name)
    return {"cases": result.get("litigation_cases", [])}


@router.get("/research/sector/{sector}")
async def analyze_sector(sector: str):
    """Analyze sector risk."""
    engine = OpenAIResearchEngine()
    result = await engine.analyze_sector(sector)
    return result
