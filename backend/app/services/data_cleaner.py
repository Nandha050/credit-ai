"""Data Cleaner — normalises and validates extracted financial data."""

from __future__ import annotations

import logging
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class DataCleaner:
    """Clean, normalise, and validate financial data before analysis."""

    @staticmethod
    def normalise_currency(value: Any) -> Optional[float]:
        """Convert a string / mixed value into a clean float."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        cleaned = str(value).replace(",", "").replace("₹", "").replace("$", "").strip()
        # Handle values in lakhs / crores
        multiplier = 1
        lower = cleaned.lower()
        if "cr" in lower:
            cleaned = lower.replace("cr", "").replace("crore", "").replace("crores", "").strip()
            multiplier = 1e7
        elif "lakh" in lower or "lac" in lower:
            cleaned = lower.replace("lakh", "").replace("lakhs", "").replace("lac", "").replace("lacs", "").strip()
            multiplier = 1e5
        try:
            return float(cleaned) * multiplier
        except ValueError:
            return None

    @staticmethod
    def clean_financial_record(record: dict[str, Any]) -> dict[str, Any]:
        """Apply normalisation to every numeric field in a record."""
        numeric_fields = [
            "revenue", "cost_of_goods", "gross_profit", "operating_expenses",
            "ebitda", "depreciation", "ebit", "interest_expense", "net_profit",
            "total_assets", "current_assets", "fixed_assets",
            "total_liabilities", "current_liabilities", "long_term_debt", "equity",
            "operating_cash_flow", "investing_cash_flow", "financing_cash_flow",
        ]
        cleaned = dict(record)
        for field in numeric_fields:
            if field in cleaned:
                cleaned[field] = DataCleaner.normalise_currency(cleaned[field])
        return cleaned

    @staticmethod
    def fill_derived_fields(record: dict[str, Any]) -> dict[str, Any]:
        """Compute derived fields if missing (e.g. gross_profit = revenue - COGS)."""
        r = dict(record)

        rev = r.get("revenue")
        cogs = r.get("cost_of_goods")
        if rev is not None and cogs is not None and r.get("gross_profit") is None:
            r["gross_profit"] = rev - cogs

        gp = r.get("gross_profit")
        opex = r.get("operating_expenses")
        if gp is not None and opex is not None and r.get("ebitda") is None:
            r["ebitda"] = gp - opex

        ebitda = r.get("ebitda")
        dep = r.get("depreciation")
        if ebitda is not None and dep is not None and r.get("ebit") is None:
            r["ebit"] = ebitda - dep

        return r

    @staticmethod
    def validate_record(record: dict[str, Any]) -> list[str]:
        """Return list of validation warnings."""
        warnings: list[str] = []

        if record.get("revenue") is not None and record["revenue"] < 0:
            warnings.append("Revenue is negative.")
        if record.get("total_assets") is not None and record.get("total_liabilities") is not None:
            if record["total_assets"] < record["total_liabilities"]:
                warnings.append("Total assets < total liabilities — possible data error.")
        if record.get("equity") is not None and record["equity"] < 0:
            warnings.append("Negative equity — company may be insolvent.")

        return warnings

    @staticmethod
    def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """Clean an entire DataFrame of financial records."""
        df = df.copy()
        # Drop fully empty rows
        df.dropna(how="all", inplace=True)
        # Strip whitespace from string columns
        for col in df.select_dtypes(include="object").columns:
            df[col] = df[col].str.strip()
        return df
