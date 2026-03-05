"""LLM Summarizer — uses LangChain + OpenAI to summarize research findings."""

from __future__ import annotations

import logging
from typing import Any

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMSummarizer:
    """Generate concise summaries and insights using LLM."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.2,
        )
        self.parser = StrOutputParser()

    async def summarize_news(self, articles: list[dict[str, Any]], company_name: str) -> str:
        """Summarize news articles into a concise research brief."""
        if not articles:
            return "No recent news articles found."

        articles_text = "\n".join(
            f"- {a.get('title', 'N/A')} ({a.get('source', 'Unknown')}): {a.get('snippet', '')}"
            for a in articles[:15]
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a senior credit analyst reviewing news about a company for a credit appraisal."),
            ("human", """Summarize the following news articles about {company_name} into a
structured research brief for a Credit Appraisal Memo. Highlight:
1. Key positive developments
2. Key risks or concerns
3. Regulatory or legal issues
4. Market sentiment

Articles:
{articles}

Provide a concise, professional summary in 200-300 words."""),
        ])

        chain = prompt | self.llm | self.parser
        return await chain.ainvoke({"company_name": company_name, "articles": articles_text})

    async def summarize_litigation(self, cases: list[dict[str, Any]], company_name: str) -> str:
        """Summarize litigation findings."""
        if not cases:
            return "No significant litigation found."

        cases_text = "\n".join(
            f"- Type: {c.get('case_type', 'N/A')}, Impact: {c.get('risk_impact', 'N/A')}, "
            f"Summary: {c.get('summary', 'N/A')}"
            for c in cases[:10]
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a legal risk analyst."),
            ("human", """Analyze the following litigation/legal findings for {company_name}.
Assess overall legal risk and potential impact on creditworthiness.

Cases:
{cases}

Provide a professional summary in 150-200 words with risk rating (Low/Medium/High/Critical)."""),
        ])

        chain = prompt | self.llm | self.parser
        return await chain.ainvoke({"company_name": company_name, "cases": cases_text})

    async def generate_executive_summary(self, analysis_data: dict[str, Any]) -> str:
        """Generate an executive summary for a CAM report."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a senior credit officer at a commercial bank."),
            ("human", """Generate a professional Executive Summary for a Credit Appraisal Memo using:

Company: {company_name}
Industry: {industry}
Risk Score: {risk_score}/100 (Grade: {risk_grade})
Decision: {decision}
Recommended Amount: ₹{recommended_amount}
Key Financial Metrics:
{financial_summary}

Research Summary:
{research_summary}

Write a 300-400 word executive summary suitable for a credit committee presentation.
Cover: company overview, financial health, risk assessment, and recommendation."""),
        ])

        chain = prompt | self.llm | self.parser
        return await chain.ainvoke(analysis_data)

    async def generate_risk_explanation(self, shap_data: dict[str, Any], risk_score: float) -> str:
        """Generate a plain-language explanation of the risk score."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an AI explainability specialist in credit risk."),
            ("human", """Explain this credit risk score of {risk_score}/100 in plain language for a
credit officer. Use the following SHAP feature contributions:

{shap_summary}

Explain:
1. Top 3 factors increasing risk
2. Top 3 factors reducing risk
3. Overall assessment

Keep it concise (150-200 words) and professional."""),
        ])

        shap_summary = "\n".join(
            f"- {k}: {v}" for k, v in shap_data.items()
        ) if shap_data else "No SHAP data available."

        chain = prompt | self.llm | self.parser
        return await chain.ainvoke({"risk_score": risk_score, "shap_summary": shap_summary})
