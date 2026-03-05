"""API Routes — Due Diligence Notes."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.models.schemas import DueDiligenceNoteCreate, DueDiligenceNoteOut

router = APIRouter()


@router.post("/due-diligence-notes", response_model=DueDiligenceNoteOut)
async def create_note(payload: DueDiligenceNoteCreate):
    """Add a due diligence note from a credit officer.

    **Request:**
    ```json
    {
      "company_id": "uuid",
      "author": "John Smith",
      "category": "management",
      "content": "Promoter has 15 years of industry experience..."
    }
    ```

    **Response:**
    ```json
    {
      "id": "uuid",
      "company_id": "uuid",
      "author": "John Smith",
      "category": "management",
      "content": "...",
      "created_at": "2025-01-01T00:00:00Z"
    }
    ```
    """
    # TODO: persist to DB
    return DueDiligenceNoteOut(
        id=uuid.uuid4(),
        created_at=datetime.utcnow(),
        **payload.model_dump(),
    )


@router.get("/due-diligence-notes/{company_id}", response_model=list[DueDiligenceNoteOut])
async def list_notes(company_id: str):
    """List all due diligence notes for a company."""
    # TODO: query DB
    return []


@router.delete("/due-diligence-notes/{note_id}")
async def delete_note(note_id: str):
    """Delete a due diligence note."""
    # TODO: delete from DB
    return {"deleted": True}
