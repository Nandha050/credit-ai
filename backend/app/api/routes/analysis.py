"""API Routes — Company Analysis."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import CompanyCreate, CompanyOut, CompanyAnalysisOut

router = APIRouter()


@router.post("/companies", response_model=CompanyOut)
async def create_company(payload: CompanyCreate):
    """Register a new company for analysis.

    **Request:**
    ```json
    {
      "name": "Acme Corp",
      "cin": "U12345MH2020PLC123456",
      "industry": "Manufacturing",
      "sector": "Steel",
      "promoter_names": ["John Doe", "Jane Doe"]
    }
    ```

    **Response:**
    ```json
    {
      "id": "uuid",
      "name": "Acme Corp",
      "cin": "U12345MH2020PLC123456",
      ...
      "created_at": "2025-01-01T00:00:00Z"
    }
    ```
    """
    # TODO: persist to DB
    import uuid
    from datetime import datetime

    return CompanyOut(
        id=uuid.uuid4(),
        created_at=datetime.utcnow(),
        **payload.model_dump(),
    )


@router.get("/company-analysis/{company_id}", response_model=CompanyAnalysisOut)
async def get_company_analysis(company_id: str):
    """Get comprehensive analysis for a company.

    **Response:** Combined view of company profile, financials, risk score,
    litigation, and news — all in one payload.

    ```json
    {
      "company": { ... },
      "financials": [ ... ],
      "risk_score": { ... },
      "litigation": [ ... ],
      "news": [ ... ]
    }
    ```
    """
    # TODO: aggregate from DB
    raise HTTPException(status_code=404, detail="Company not found.")
