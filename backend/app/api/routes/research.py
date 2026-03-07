"""API Routes — Research (News, Litigation, Sector, Regulatory).

Multi-source pipeline:
  1. Google News RSS  — FREE, unlimited, no API key (PRIMARY)
  2. SerpAPI / NewsAPI — paid, rate-limited (SECONDARY, best-effort)
  3. Keyword-based litigation detection from news articles
  4. LLM summarisation of REAL data only
"""

from __future__ import annotations

import logging

from fastapi import APIRouter
from pydantic import BaseModel

from app.models.database import get_db
from app.models.orm import (
    make_news_article, make_litigation_case,
    SentimentEnum, LitigationStatusEnum,
)
from app.services.openai_research import OpenAIResearchEngine
from app.services.llm_summarizer import LLMSummarizer
from app.services.news_collector import NewsCollector
from app.services.news_crawler import NewsCrawler
from app.services.litigation_checker import LitigationChecker

logger = logging.getLogger(__name__)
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
    """Run full research pipeline: Google News RSS primary, paid APIs secondary."""
    db = get_db()
    engine = OpenAIResearchEngine()
    summarizer = LLMSummarizer()
    collector = NewsCollector()

    # ── Step 1: Google News RSS (FREE, unlimited) ──────────
    rss_result = await collector.full_research(
        company_name=payload.company_name,
        promoter_names=payload.promoters or [],
        sector=payload.sector,
    )
    company_news: list[dict] = rss_result.get("company_news", [])
    promoter_news: list[dict] = rss_result.get("promoter_news", [])
    sector_news: list[dict] = rss_result.get("sector_news", [])
    rss_litigation: list[dict] = rss_result.get("litigation", [])

    logger.info(
        "Google News RSS: %d company, %d promoter, %d sector news, %d litigation indicators",
        len(company_news), len(promoter_news), len(sector_news), len(rss_litigation),
    )

    # ── Step 2: SerpAPI / NewsAPI (best-effort secondary) ──
    paid_news: list[dict] = []
    paid_litigation: list[dict] = []
    seen_urls = {a.get("url") for a in company_news if a.get("url")}

    crawler = NewsCrawler()
    try:
        serp = await crawler.search_serp(f"{payload.company_name} India", num_results=10)
        for a in serp:
            if a.get("url") not in seen_urls:
                seen_urls.add(a.get("url"))
                paid_news.append(a)
    except Exception as e:
        logger.warning("SerpAPI news (secondary): %s", e)

    try:
        napi = await crawler.search_newsapi(payload.company_name, days_back=180)
        for a in napi:
            if a.get("url") not in seen_urls:
                seen_urls.add(a.get("url"))
                paid_news.append(a)
    except Exception as e:
        logger.warning("NewsAPI (secondary): %s", e)

    lit_checker = LitigationChecker()
    try:
        paid_litigation = await lit_checker.search_litigation(payload.company_name)
    except Exception as e:
        logger.warning("SerpAPI litigation (secondary): %s", e)

    # Merge all news
    all_news = company_news + paid_news
    all_litigation = rss_litigation + paid_litigation

    # ── Step 3: LLM analysis for regulatory data and sector risk ──
    regulatory = await engine.research_regulatory(payload.company_name, payload.sector)
    sector_risk = await engine.analyze_sector(payload.sector)

    # ── Step 4: LLM summaries of REAL data ──
    news_summary = await summarizer.summarize_news(all_news, payload.company_name)
    litigation_summary = await summarizer.summarize_litigation(all_litigation, payload.company_name)

    rbi_data = regulatory.get("rbi_data", {})
    mca_data = regulatory.get("mca_data", {})
    ecourts_data = regulatory.get("ecourts_data", {})
    cibil_data = regulatory.get("cibil_data", {})

    # Determine overall sentiment
    overall_sentiment = rss_result.get("overall_sentiment", "neutral")

    # ── Step 5: Persist to Mongo if company_id provided ──
    if payload.company_id:
        await db.news_articles.delete_many({"company_id": payload.company_id})
        await db.litigation_cases.delete_many({"company_id": payload.company_id})

        for article in (all_news or [])[:30]:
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

        for case in (all_litigation or []):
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
        "news": all_news[:30],
        "news_summary": news_summary,
        "news_count": len(all_news),
        "promoter_news": promoter_news[:10],
        "sector_news": sector_news[:10],
        "litigation": all_litigation,
        "litigation_count": len(all_litigation),
        "litigation_summary": litigation_summary,
        "sector_risk": sector_risk,
        "mca_data": mca_data,
        "ecourts_data": ecourts_data,
        "rbi_data": rbi_data,
        "cibil_data": cibil_data,
        "overall_sentiment": overall_sentiment,
        "negative_news_count": rss_result.get("negative_news_count", 0),
        "positive_news_count": rss_result.get("positive_news_count", 0),
        "research_confidence": "high" if all_news else "low",
        "data_source": "google_news_rss" if company_news else ("paid_api" if paid_news else "none"),
    }


@router.get("/research/news/{company_name}")
async def search_news(company_name: str):
    """Search news — Google News RSS primary, paid APIs secondary."""
    collector = NewsCollector()
    articles = await collector.fetch_company_news(company_name)

    # Try paid APIs for additional coverage
    if len(articles) < 5:
        crawler = NewsCrawler()
        seen = {a.get("url") for a in articles if a.get("url")}
        try:
            serp = await crawler.search_serp(f"{company_name} India", num_results=10)
            articles.extend(a for a in serp if a.get("url") not in seen)
        except Exception:
            pass
        try:
            napi = await crawler.search_newsapi(company_name, days_back=180)
            articles.extend(a for a in napi if a.get("url") not in seen)
        except Exception:
            pass

    return {"articles": articles, "count": len(articles), "data_source": "google_news_rss"}


@router.get("/research/litigation/{company_name}")
async def search_litigation(company_name: str):
    """Detect litigation from news (keyword-based) + paid API."""
    collector = NewsCollector()
    news = await collector.fetch_company_news(company_name, max_results=20)
    cases = collector.detect_litigation_from_news(news)

    # Try paid API for additional
    lit_checker = LitigationChecker()
    try:
        paid = await lit_checker.search_litigation(company_name)
        cases.extend(paid)
    except Exception:
        pass

    return {"cases": cases, "count": len(cases), "data_source": "google_news_rss"}


@router.get("/research/sector/{sector}")
async def analyze_sector(sector: str):
    """Analyze sector risk."""
    engine = OpenAIResearchEngine()
    result = await engine.analyze_sector(sector)
    return result
