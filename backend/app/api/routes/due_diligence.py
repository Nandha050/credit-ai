"""API Routes — Due Diligence Notes (MongoDB / Motor)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.database import get_db
from app.models.orm import make_due_diligence_note
from app.models.schemas import DueDiligenceNoteCreate, DueDiligenceNoteOut, _mongo_to_out

router = APIRouter()


@router.post("/due-diligence-notes", response_model=DueDiligenceNoteOut)
async def create_note(payload: DueDiligenceNoteCreate):
    """Add a due diligence note from a credit officer."""
    db = get_db()
    doc = make_due_diligence_note(**payload.model_dump())
    await db.due_diligence_notes.insert_one(doc)
    return DueDiligenceNoteOut(**_mongo_to_out(doc))


@router.get("/due-diligence-notes/{company_id}", response_model=list[DueDiligenceNoteOut])
async def list_notes(company_id: str):
    """List all due diligence notes for a company."""
    db = get_db()
    cursor = db.due_diligence_notes.find({"company_id": company_id}).sort("created_at", -1)
    docs = await cursor.to_list(length=500)
    return [DueDiligenceNoteOut(**_mongo_to_out(d)) for d in docs]


@router.delete("/due-diligence-notes/{note_id}")
async def delete_note(note_id: str):
    """Delete a due diligence note."""
    db = get_db()
    result = await db.due_diligence_notes.delete_one({"_id": note_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found.")
    return {"deleted": True}
