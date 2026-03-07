"""LLM Summarizer — OpenRouter (primary) + Gemini fallback for summarization."""

from __future__ import annotations

import asyncio
import logging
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


class LLMSummarizer:
    """Generate concise summaries and insights using OpenRouter (primary) + Gemini (fallback)."""

    def __init__(self):
        self._client = (
            AsyncOpenAI(
                api_key=settings.OPENROUTER_API_KEY,
                base_url=settings.OPENROUTER_BASE_URL,
            )
            if OPENROUTER_AVAILABLE else None
        )
        self._gemini = (
            genai.GenerativeModel(settings.MODEL_FALLBACK)
            if GEMINI_AVAILABLE else None
        )

    async def _chat(self, system: str, user: str, max_tokens: int = 800) -> str:
        """Try OpenRouter first, fall back to Gemini on failure."""
        # ── Primary: OpenRouter ──
        if self._client:
            try:
                response = await self._client.chat.completions.create(
                    model=settings.MODEL_INGESTION,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    temperature=0.2,
                    max_tokens=max_tokens,
                )
                return response.choices[0].message.content.strip()
            except Exception as e:
                logger.warning(f"OpenRouter summarization failed ({e}), trying Gemini fallback...")

        # ── Fallback: Gemini with retry ──
        if self._gemini:
            full_prompt = system + "\n\n" + user
            for attempt in range(3):
                try:
                    response = await asyncio.to_thread(
                        self._gemini.generate_content,
                        full_prompt,
                        generation_config=genai.types.GenerationConfig(
                            temperature=0.2,
                            max_output_tokens=max_tokens,
                        ),
                    )
                    return response.text.strip()
                except Exception as e:
                    if "429" in str(e) and attempt < 2:
                        wait = (attempt + 1) * 3
                        logger.warning(f"Gemini 429 rate limit, retrying in {wait}s (attempt {attempt + 1}/3)")
                        await asyncio.sleep(wait)
                        continue
                    logger.error(f"Gemini fallback summarization failed: {e}")
                    break

        raise RuntimeError("No LLM available for summarization")

    async def summarize_news(self, articles: list[dict[str, Any]], company_name: str) -> str:
        """Summarize news articles into a concise research brief."""
        if not articles:
            return "No recent news articles found."

        articles_text = "\n".join(
            f"- {a.get('title', 'N/A')} ({a.get('source', 'Unknown')}): {a.get('snippet', '')}"
            for a in articles[:15]
        )

        system = "You are a senior credit analyst reviewing news about a company for a credit appraisal."
        user = f"""Summarize the following news articles about {company_name} into a
structured research brief for a Credit Appraisal Memo. Highlight:
1. Key positive developments
2. Key risks or concerns
3. Regulatory or legal issues
4. Market sentiment

Articles:
{articles_text}

Provide a concise, professional summary in 200-300 words."""

        try:
            return await self._chat(system, user)
        except Exception as e:
            logger.error("LLM summarize_news failed: %s", e)
            return f"News summary unavailable (LLM error). {len(articles)} articles found."

    async def summarize_litigation(self, cases: list[dict[str, Any]], company_name: str) -> str:
        """Summarize litigation findings."""
        if not cases:
            return "No significant litigation found."

        cases_text = "\n".join(
            f"- Type: {c.get('case_type', 'N/A')}, Impact: {c.get('risk_impact', 'N/A')}, "
            f"Summary: {c.get('summary', 'N/A')}"
            for c in cases[:10]
        )

        system = "You are a legal risk analyst."
        user = f"""Analyze the following litigation/legal findings for {company_name}.
Assess overall legal risk and potential impact on creditworthiness.

Cases:
{cases_text}

Provide a professional summary in 150-200 words with risk rating (Low/Medium/High/Critical)."""

        try:
            return await self._chat(system, user)
        except Exception as e:
            logger.error("LLM summarize_litigation failed: %s", e)
            return f"Litigation summary unavailable (LLM error). {len(cases)} cases found."

    async def generate_executive_summary(self, analysis_data: dict[str, Any]) -> str:
        """Generate an executive summary for a CAM report."""
        system = "You are a senior credit officer at a commercial bank."
        user = f"""Generate a professional Executive Summary for a Credit Appraisal Memo using:

Company: {analysis_data.get('company_name', 'N/A')}
Industry: {analysis_data.get('industry', 'N/A')}
Risk Score: {analysis_data.get('risk_score', 'N/A')}/100 (Grade: {analysis_data.get('risk_grade', 'N/A')})
Decision: {analysis_data.get('decision', 'N/A')}
Recommended Amount: ₹{analysis_data.get('recommended_amount', 'N/A')}
Key Financial Metrics:
{analysis_data.get('financial_summary', 'N/A')}

Research Summary:
{analysis_data.get('research_summary', 'N/A')}

Write a 300-400 word executive summary suitable for a credit committee presentation.
Cover: company overview, financial health, risk assessment, and recommendation."""

        try:
            return await self._chat(system, user, max_tokens=1200)
        except Exception as e:
            logger.error("LLM generate_executive_summary failed: %s", e)
            return "Executive summary unavailable (LLM error). Please review raw data."

    async def generate_risk_explanation(self, shap_data: dict[str, Any], risk_score: float) -> str:
        """Generate a plain-language explanation of the risk score."""
        shap_summary = "\n".join(
            f"- {k}: {v}" for k, v in shap_data.items()
        ) if shap_data else "No SHAP data available."

        system = "You are an AI explainability specialist in credit risk."
        user = f"""Explain this credit risk score of {risk_score}/100 in plain language for a
credit officer. Use the following SHAP feature contributions:

{shap_summary}

Explain:
1. Top 3 factors increasing risk
2. Top 3 factors reducing risk
3. Overall assessment

Keep it concise (150-200 words) and professional."""

        try:
            return await self._chat(system, user)
        except Exception as e:
            logger.error("LLM generate_risk_explanation failed: %s", e)
            return f"Risk explanation unavailable (LLM error). Score: {risk_score}/100."

    # ── Due-diligence impact summarization ───────────────────────────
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

        system = ("You are a senior credit risk analyst assessing how due-diligence "
                   "findings should influence the credit decision for an Indian corporate loan.")
        user = f"""Assess the due-diligence impact for {company_name}:

Credit Officer Notes:
{notes_text}

GST Analysis:
{gst_text or "Not assessed"}

Bank Statement Analysis:
{bank_text or "Not assessed"}

MCA / Regulatory Findings:
{mca_text or "Not assessed"}

Provide a structured 200-300 word impact assessment covering:
1. Severity of issues found (Low / Medium / High / Critical)
2. How they affect each of the Five Cs of Credit
3. Recommended adjustments (raise rate, lower limit, add conditions, reject)
Keep it professional and actionable."""

        try:
            return await self._chat(system, user, max_tokens=1000)
        except Exception as e:
            logger.error("LLM summarize_due_diligence_impact failed: %s", e)
            return "Due-diligence impact summary unavailable (LLM error)."
