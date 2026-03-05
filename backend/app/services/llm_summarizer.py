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

    # ── New: Due-diligence impact summarization ──────────────────────
    async def summarize_due_diligence_impact(
        self,
        dd_notes: list[dict[str, Any]],
        gst_analysis: dict[str, Any] | None,
        banking_analysis: dict[str, Any] | None,
        mca_data: dict[str, Any] | None,
        company_name: str,
    ) -> str:
        """Summarize how due-diligence findings affect the credit decision."""
        if not any([dd_notes, gst_analysis, banking_analysis, mca_data]):
            return "No due-diligence data available for impact assessment."

        notes_text = "\n".join(
            f"- [{n.get('category', 'general').upper()}] {n.get('content', '')}"
            for n in (dd_notes or [])
        ) or "None"

        gst_text = ""
        if gst_analysis:
            gst_text = (
                f"ITC Mismatch: {gst_analysis.get('itc_mismatch_pct', 'N/A')}%, "
                f"Revenue Consistent: {gst_analysis.get('revenue_consistent', 'N/A')}, "
                f"Circular Trading Risk: {gst_analysis.get('circular_trading_risk', 'N/A')}"
            )

        bank_text = ""
        if banking_analysis:
            bank_text = (
                f"Banking Health Score: {banking_analysis.get('banking_health_score', 'N/A')}, "
                f"Average Bank Balance: ₹{banking_analysis.get('average_bank_balance', 0):,.0f}, "
                f"Cheque Returns: {banking_analysis.get('cheque_return_ratio', 'N/A')}%, "
                f"Circular Transactions: {banking_analysis.get('circular_transactions_detected', 'N/A')}"
            )

        mca_text = ""
        if mca_data:
            mca_text = (
                f"Charges: {mca_data.get('charges_found', 0)}, "
                f"Director Disqualifications: {mca_data.get('director_disqualifications', 0)}, "
                f"Risk Flags: {', '.join(mca_data.get('risk_flags', []))}"
            )

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a senior credit risk analyst assessing how due-diligence "
             "findings should influence the credit decision for an Indian corporate loan."),
            ("human", """Assess the due-diligence impact for {company_name}:

Credit Officer Notes:
{notes}

GST Analysis:
{gst}

Bank Statement Analysis:
{banking}

MCA / Regulatory Findings:
{mca}

Provide a structured 200-300 word impact assessment covering:
1. Severity of issues found (Low / Medium / High / Critical)
2. How they affect each of the Five Cs of Credit
3. Recommended adjustments (raise rate, lower limit, add conditions, reject)
Keep it professional and actionable."""),
        ])

        chain = prompt | self.llm | self.parser
        return await chain.ainvoke({
            "company_name": company_name,
            "notes": notes_text,
            "gst": gst_text or "Not assessed",
            "banking": bank_text or "Not assessed",
            "mca": mca_text or "Not assessed",
        })
