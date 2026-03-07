"""Document Processor — PyMuPDF + pdfplumber + Tesseract OCR + LLM extraction.

Uses pdfplumber for table extraction, PyMuPDF for text, Tesseract for scanned
PDFs, and OpenRouter LLM (primary) with Gemini fallback for extraction.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Primary: OpenRouter via openai SDK ──
try:
    from openai import AsyncOpenAI
    OPENROUTER_AVAILABLE = bool(settings.OPENROUTER_API_KEY)
except ImportError:
    OPENROUTER_AVAILABLE = False

# ── Fallback: Google Gemini SDK ──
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


# ── LLM Extraction Prompt — Indian-context financial data ──
FINANCIAL_EXTRACTION_PROMPT = """You are an expert Indian chartered accountant and credit analyst.
Extract ALL financial data from the following document text into a structured JSON object.

IMPORTANT RULES:
- All monetary values should be in Indian Rupees (INR) as raw numbers (no lakhs/crores notation — convert to absolute values)
  - 1 Lakh = 100,000
  - 1 Crore = 10,000,000
  - "₹15.5 Cr" = 155000000
  - "₹2,50,000" = 250000
- If a value is in thousands, lakhs, or crores, convert it to absolute number
- For percentages, return the decimal (e.g., 15%% → 0.15)
- Return null for fields not found in the document
- Detect the fiscal year from the document (e.g., "FY 2023-24", "March 2024", "AY 2024-25")

Extract these fields:
{
  "fiscal_year": "string (e.g., FY2023-24)",
  "revenue": "total revenue/turnover/sales/income from operations in INR",
  "cost_of_goods": "cost of goods sold/materials consumed in INR",
  "gross_profit": "gross profit in INR",
  "operating_expenses": "total operating/admin expenses in INR",
  "ebitda": "EBITDA / operating profit before depreciation in INR",
  "depreciation": "depreciation and amortisation in INR",
  "ebit": "EBIT / operating profit in INR",
  "interest_expense": "interest/finance cost in INR",
  "net_profit": "net profit after tax (PAT) in INR",
  "total_assets": "total assets in INR",
  "current_assets": "total current assets in INR",
  "fixed_assets": "total fixed/non-current assets in INR",
  "inventory": "inventory/stock in INR",
  "receivables": "trade receivables/sundry debtors in INR",
  "cash_and_bank": "cash and bank balances in INR",
  "total_liabilities": "total liabilities in INR",
  "current_liabilities": "total current liabilities in INR",
  "long_term_debt": "long-term borrowings/term loans in INR",
  "equity": "total shareholders equity/net worth in INR",
  "share_capital": "paid-up share capital in INR",
  "reserves_surplus": "reserves and surplus in INR",
  "secured_loans": "secured loans/borrowings in INR",
  "unsecured_loans": "unsecured loans/borrowings in INR",
  "operating_cash_flow": "cash from operating activities in INR",
  "investing_cash_flow": "cash from investing activities in INR",
  "financing_cash_flow": "cash from financing activities in INR",
  "contingent_liabilities": "contingent liabilities in INR",
  "promoter_holding_pct": "promoter shareholding percentage as decimal",
  "sundry_debtors": "trade receivables in INR",
  "sundry_creditors": "trade payables in INR"
}

ALSO detect and return:
{
  "document_type": "one of: balance_sheet, profit_loss, cash_flow, gst_return, gstr_2a, gstr_3b, gstr_1, bank_statement, audit_report, itr, credit_rating, annual_report, cma_data, other",
  "company_name_detected": "company name if found in document",
  "gstin_detected": ["list of GSTIN numbers found"],
  "period": "reporting period (e.g., April 2023 - March 2024)",
  "auditor_name": "statutory auditor name if found",
  "audit_qualification": "any audit qualifications/emphasis of matter"
}

For GST documents, also extract:
{
  "gstr3b_taxable_value": "total taxable value from GSTR-3B",
  "gstr3b_itc_claimed": "total ITC claimed in GSTR-3B",
  "gstr2a_itc_available": "total ITC available in GSTR-2A",
  "gstr1_outward_taxable": "total outward taxable value from GSTR-1",
  "igst": "IGST amount",
  "cgst": "CGST amount",
  "sgst": "SGST/UTGST amount"
}

For Bank Statements, also extract:
{
  "average_bank_balance": "average monthly balance",
  "peak_balance": "highest balance seen",
  "lowest_balance": "lowest balance seen",
  "total_credits": "total credits in period",
  "total_debits": "total debits in period",
  "emi_outflows": "total EMI/loan repayment outflows detected",
  "cheque_returns_count": "number of cheque returns/bounces",
  "inward_return_count": "inward cheque returns",
  "circular_transactions_flag": "true if same amount going out and coming back"
}

Document text:
---
{document_text}
---

Return ONLY the JSON object, no markdown or explanation."""


GST_ANALYSIS_PROMPT = """You are an expert Indian GST analyst specializing in credit risk assessment.
Analyze the following GST-related data extracted from documents and provide a comprehensive analysis.

Focus on:
1. GSTR-2A vs GSTR-3B ITC reconciliation — flag any mismatch > 10%%
2. Revenue consistency between GSTR-1, GSTR-3B, and financial statements
3. Circular trading indicators (same parties as both supplier and buyer)
4. Suspicious invoice patterns
5. GST compliance history

Data:
{gst_data}

Company financial data for cross-reference:
{financial_data}

Return a JSON object:
{{
  "itc_mismatch_pct": "percentage mismatch between 2A and 3B ITC",
  "revenue_consistent": "boolean — is revenue consistent across filings",
  "circular_trading_risk": "boolean — any circular trading indicators",
  "risk_level": "low / medium / high / critical",
  "risk_flags": ["list of specific risk flags"],
  "detailed_findings": "paragraph explaining each finding",
  "gstr_2a_vs_3b_analysis": "specific analysis of ITC reconciliation",
  "compliance_score": "0-100 score for GST compliance"
}}

Return ONLY valid JSON."""


BANK_ANALYSIS_PROMPT = """You are an expert Indian banking analyst for credit underwriting.
Analyze the following bank statement data and provide a comprehensive assessment.

Focus on:
1. Cash flow patterns and volatility
2. Cheque bouncing / return ratios
3. EMI regularity and debt servicing capacity
4. Circular transactions (round-tripping)
5. Seasonal patterns
6. Average balance maintenance
7. Signs of stress (frequent low balances, overdraft usage)

Bank data:
{bank_data}

Return a JSON object:
{{
  "banking_health_score": "0-100 overall health score",
  "average_bank_balance": "calculated average balance",
  "cheque_return_ratio": "percentage of cheques returned",
  "emi_obligations": "estimated monthly EMI obligations",
  "circular_transactions_detected": "boolean",
  "cash_flow_volatility": "low / medium / high",
  "debt_servicing_capacity": "strong / adequate / stressed / weak",
  "risk_flags": ["list of specific flags"],
  "detailed_findings": "paragraph with analysis",
  "monthly_pattern": "description of monthly cash flow pattern"
}}

Return ONLY valid JSON."""


def _get_openrouter_client() -> AsyncOpenAI | None:
    """Create an OpenRouter client (uses openai SDK with custom base_url)."""
    if not OPENROUTER_AVAILABLE:
        return None
    return AsyncOpenAI(
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
    )


def _get_gemini_fallback():
    """Create a Gemini GenerativeModel for fallback."""
    if not GEMINI_AVAILABLE:
        return None
    return genai.GenerativeModel(settings.MODEL_FALLBACK)


async def _gemini_generate(model, prompt: str, max_tokens: int = 2000, temperature: float = 0.1) -> str:
    """Call Gemini with retry on 429 rate-limit errors."""
    for attempt in range(3):
        try:
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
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
    raise RuntimeError("Gemini retries exhausted")


def _strip_json_fences(text: str) -> str:
    """Remove markdown code fences from LLM output."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?\s*```$", "", text)
    return text.strip()


class DocumentProcessor:
    """Process documents using PyMuPDF + pdfplumber + Tesseract + LLM extraction."""

    def __init__(self):
        self._llm = _get_openrouter_client()
        self._gemini = _get_gemini_fallback()

    # ── Document Parsing ─────────────────────────────────────────────

    async def parse_document(self, file_path: str) -> dict[str, Any]:
        """Parse a document: PyMuPDF text + pdfplumber tables + Tesseract OCR fallback."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        text = ""
        tables: list[str] = []
        method = "unknown"

        if suffix == ".pdf":
            # Step 1: Try PyMuPDF for digital text
            try:
                import fitz
                doc = fitz.open(file_path)
                page_texts = [page.get_text() for page in doc]
                text = "\n".join(page_texts)
                doc.close()
                method = "pymupdf"
            except Exception as e:
                logger.warning(f"PyMuPDF failed for {path.name}: {e}")

            # Step 2: If too little text, fallback to Tesseract OCR
            if len(text.strip()) < 100:
                try:
                    from app.services.ocr_processor import OCRProcessor
                    ocr = OCRProcessor()
                    result = await ocr.process(file_path)
                    text = result["text"]
                    method = "tesseract_ocr"
                    logger.info(f"OCR extracted {len(text)} chars from {path.name}")
                except Exception as e:
                    logger.error(f"Tesseract OCR failed for {path.name}: {e}")

            # Step 3: Extract tables with pdfplumber (always attempt)
            try:
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_tables = page.extract_tables()
                        if page_tables:
                            for tbl in page_tables:
                                if tbl:
                                    rows = []
                                    for row in tbl:
                                        cleaned = [str(c).strip() if c else "" for c in row]
                                        rows.append(" | ".join(cleaned))
                                    tables.append("\n".join(rows))
                if tables:
                    logger.info(f"pdfplumber extracted {len(tables)} tables from {path.name}")
            except Exception as e:
                logger.warning(f"pdfplumber table extraction failed for {path.name}: {e}")

        elif suffix in (".png", ".jpg", ".jpeg", ".tiff", ".bmp"):
            try:
                from app.services.ocr_processor import OCRProcessor
                ocr = OCRProcessor()
                result = await ocr.process(file_path)
                text = result["text"]
                method = "tesseract_ocr"
            except Exception as e:
                logger.error(f"Image OCR failed for {path.name}: {e}")
        else:
            logger.warning(f"Unsupported file type: {suffix}")

        if not text.strip():
            return {"text": "", "tables": [], "method": "failed", "file_name": path.name}

        return {
            "text": text,
            "tables": tables,
            "method": method,
            "file_name": path.name,
        }

    # ── LLM Financial Extraction ─────────────────────────────────────

    async def extract_financials_with_llm(
        self,
        text: str,
        tables: list[str] | None = None,
    ) -> dict[str, Any]:
        """Use OpenRouter (primary) or Gemini (fallback) to extract financial data.

        Merges LLM output with regex fallback to maximize data capture.
        """
        full_text = text[:80000]
        if tables:
            table_text = "\n\n--- TABLES ---\n" + "\n\n".join(t[:5000] for t in tables[:20])
            full_text = full_text + table_text[:40000]

        prompt = FINANCIAL_EXTRACTION_PROMPT.replace("{document_text}", full_text)
        system_msg = "You are a financial data extraction expert specializing in Indian corporate documents. Always return valid JSON."

        llm_data: dict[str, Any] = {}

        # ── Primary: OpenRouter ──
        if self._llm:
            try:
                response = await self._llm.chat.completions.create(
                    model=settings.MODEL_INGESTION,
                    messages=[
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.1,
                    max_tokens=3000,
                )
                raw_content = response.choices[0].message.content or ""
                content = _strip_json_fences(raw_content)
                llm_data = json.loads(content)
                if not isinstance(llm_data, dict):
                    logger.warning("LLM returned non-dict type: %s", type(llm_data))
                    llm_data = {}
                non_null = len([k for k, v in llm_data.items() if v is not None])
                logger.info("OpenRouter extracted %d non-null fields", non_null)
            except json.JSONDecodeError as e:
                logger.warning("OpenRouter returned invalid JSON: %s — content: %.200s", e, raw_content)
            except Exception as e:
                logger.warning("OpenRouter extraction failed: %s", e)

        # ── Fallback: Gemini (only if OpenRouter returned nothing) ──
        if not llm_data and self._gemini:
            try:
                full_prompt = system_msg + "\n\n" + prompt
                raw_content = await _gemini_generate(self._gemini, full_prompt, max_tokens=3000)
                content = _strip_json_fences(raw_content)
                llm_data = json.loads(content)
                if not isinstance(llm_data, dict):
                    llm_data = {}
                non_null = len([k for k, v in llm_data.items() if v is not None])
                logger.info("Gemini fallback extracted %d non-null fields", non_null)
            except json.JSONDecodeError as e:
                logger.warning("Gemini returned invalid JSON: %s — content: %.200s", e, raw_content)
            except Exception as e:
                logger.error("Gemini fallback extraction failed: %s", e)

        # ── Always run regex as supplement ──
        regex_data = await self._regex_fallback(text)

        # Merge: LLM is primary, regex fills gaps
        merged = {**regex_data}  # start with regex
        for k, v in llm_data.items():
            if v is not None:
                merged[k] = v  # LLM overrides regex for non-null values

        non_null_final = len([k for k, v in merged.items() if v is not None])
        logger.info("Final merged extraction: %d non-null fields (LLM + regex)", non_null_final)

        if not merged or non_null_final == 0:
            logger.warning("Extraction produced no data from document text (%d chars)", len(text))

        return merged

    # ── GST Analysis ─────────────────────────────────────────────────

    async def analyze_gst_with_llm(
        self,
        gst_text: str,
        financial_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Use OpenRouter (primary) or Gemini (fallback) to analyze GST data."""
        if not self._llm and not self._gemini:
            return {"status": "llm_unavailable", "risk_flags": []}

        prompt = GST_ANALYSIS_PROMPT.replace(
            "{gst_data}", gst_text[:10000]
        ).replace(
            "{financial_data}", json.dumps(financial_data or {}, default=str)[:5000]
        )
        system_msg = "You are an Indian GST compliance expert. Return valid JSON only."

        # ── Primary: OpenRouter ──
        if self._llm:
            try:
                response = await self._llm.chat.completions.create(
                    model=settings.MODEL_INGESTION,
                    messages=[
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.1,
                    max_tokens=1000,
                )
                content = _strip_json_fences(response.choices[0].message.content)
                return json.loads(content)
            except Exception as e:
                logger.warning(f"OpenRouter GST analysis failed ({e}), trying Gemini fallback...")

        # ── Fallback: Gemini ──
        if self._gemini:
            try:
                full_prompt = system_msg + "\n\n" + prompt
                content = await _gemini_generate(self._gemini, full_prompt, max_tokens=1000)
                content = _strip_json_fences(content)
                return json.loads(content)
            except Exception as e:
                logger.error(f"Gemini fallback GST analysis also failed: {e}")

        return {"status": "error", "risk_flags": []}

    # ── Bank Statement Analysis ──────────────────────────────────────

    async def analyze_bank_statement_with_llm(
        self,
        bank_text: str,
    ) -> dict[str, Any]:
        """Use OpenRouter (primary) or Gemini (fallback) to analyze bank statement."""
        if not self._llm and not self._gemini:
            return {"status": "llm_unavailable", "risk_flags": []}

        prompt = BANK_ANALYSIS_PROMPT.replace("{bank_data}", bank_text[:15000])
        system_msg = "You are an Indian banking analysis expert. Return valid JSON only."

        # ── Primary: OpenRouter ──
        if self._llm:
            try:
                response = await self._llm.chat.completions.create(
                    model=settings.MODEL_INGESTION,
                    messages=[
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.1,
                    max_tokens=1000,
                )
                content = _strip_json_fences(response.choices[0].message.content)
                return json.loads(content)
            except Exception as e:
                logger.warning(f"OpenRouter bank analysis failed ({e}), trying Gemini fallback...")

        # ── Fallback: Gemini ──
        if self._gemini:
            try:
                full_prompt = system_msg + "\n\n" + prompt
                content = await _gemini_generate(self._gemini, full_prompt, max_tokens=1000)
                content = _strip_json_fences(content)
                return json.loads(content)
            except Exception as e:
                logger.error(f"Gemini fallback bank analysis also failed: {e}")

        return {"status": "error", "risk_flags": []}

    # ── Document Type Detection ──────────────────────────────────────

    async def detect_document_type_with_llm(self, text: str) -> str:
        """Use OpenRouter (primary) or Gemini (fallback) to detect document type."""
        if not self._llm and not self._gemini:
            from app.services.document_parser import DocumentParser
            return DocumentParser.detect_document_type(text)

        classify_prompt = ("Classify this Indian financial document. Return ONLY one word from: "
                          "balance_sheet, profit_loss, cash_flow, gst_return, gstr_2a, gstr_3b, gstr_1, "
                          "bank_statement, audit_report, itr, credit_rating, annual_report, cma_data, "
                          "sanction_letter, shareholding_pattern, board_resolution, mca_filing, "
                          "valuation_report, cibil_report, project_report, other\n\n" + text[:5000])

        # ── Primary: OpenRouter ──
        if self._llm:
            try:
                response = await self._llm.chat.completions.create(
                    model=settings.MODEL_INGESTION,
                    messages=[{"role": "user", "content": classify_prompt}],
                    temperature=0,
                    max_tokens=20,
                )
                return response.choices[0].message.content.strip().lower().replace(" ", "_")
            except Exception as e:
                logger.warning(f"OpenRouter doc-type detection failed ({e}), trying Gemini fallback...")

        # ── Fallback: Gemini ──
        if self._gemini:
            try:
                content = await _gemini_generate(self._gemini, classify_prompt, max_tokens=20, temperature=0)
                return content.strip().lower().replace(" ", "_")
            except Exception as e:
                logger.error(f"Gemini fallback doc-type detection also failed: {e}")

        from app.services.document_parser import DocumentParser
        return DocumentParser.detect_document_type(text)

    # ── Regex Fallback ───────────────────────────────────────────────

    async def _regex_fallback(self, text: str) -> dict[str, Any]:
        """Fallback to regex-based extraction when LLM is unavailable."""
        from app.services.financial_extractor import FinancialExtractor

        extractor = FinancialExtractor()
        data = await extractor.extract_from_text(text)
        ratios = extractor.compute_ratios(data)
        data.update(ratios)
        return data

    # ── Full Pipeline ────────────────────────────────────────────────

    async def full_process(self, file_path: str) -> dict[str, Any]:
        """Complete pipeline: parse → LLM extract → structured data."""
        # Step 1: Parse document
        parsed = await self.parse_document(file_path)
        text = parsed["text"]
        tables = parsed.get("tables", [])

        if not text:
            return {
                "text": "",
                "financials": {},
                "doc_type": "other",
                "method": "failed",
                "gst_analysis": None,
                "banking_analysis": None,
            }

        # Step 2: Detect document type
        doc_type = await self.detect_document_type_with_llm(text)

        # Step 3: Extract financials with LLM
        financials = await self.extract_financials_with_llm(text, tables)

        # Ensure financials is a dict (handle LLM returning None/list)
        if not isinstance(financials, dict):
            logger.warning("LLM returned non-dict financials: %s, falling back to regex", type(financials))
            financials = await self._regex_fallback(text)

        # Step 4: Specialized analyses
        gst_analysis = None
        banking_analysis = None

        # Run GST analysis for GST docs OR if GST data found in financials
        gst_fields = ("gstr3b_taxable_value", "gstr3b_itc_claimed", "gstr2a_itc_available",
                      "gstr1_outward_taxable", "gstin_detected")
        has_gst_data = any(financials.get(k) for k in gst_fields)
        if doc_type in ("gst_return", "gstr_2a", "gstr_3b", "gstr_1") or has_gst_data:
            gst_analysis = await self.analyze_gst_with_llm(text, financials)

        if doc_type in ("bank_statement", "bank_passbook"):
            banking_analysis = await self.analyze_bank_statement_with_llm(text)

        return {
            "text": text,
            "financials": financials,
            "doc_type": doc_type,
            "method": parsed["method"],
            "gst_analysis": gst_analysis,
            "banking_analysis": banking_analysis,
        }


# Backward compatibility alias
DoclingProcessor = DocumentProcessor
