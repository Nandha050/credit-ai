"""MongoDB connection via Motor (async driver)."""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import get_settings

settings = get_settings()

# ── Global client & database references (set on startup) ──
_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db():
    """Open Motor connection — called once at startup."""
    global _client, _db
    _client = AsyncIOMotorClient(settings.MONGO_URL)
    _db = _client[settings.MONGO_DB_NAME]
    # Clean up legacy docs where cin/pan was stored as null
    await _db.companies.update_many({"cin": None}, {"$unset": {"cin": ""}})
    await _db.companies.update_many({"pan": None}, {"$unset": {"pan": ""}})
    # Drop old index if it exists (may have been non-sparse)
    try:
        await _db.companies.drop_index("cin_1")
    except Exception:
        pass
    # Create indexes for fast lookups
    await _db.companies.create_index("cin", unique=True, sparse=True)
    await _db.documents.create_index("company_id")
    await _db.financial_records.create_index("company_id")
    await _db.litigation_cases.create_index("company_id")
    await _db.news_articles.create_index("company_id")
    await _db.risk_scores.create_index([("company_id", 1), ("scored_at", -1)])
    await _db.cam_reports.create_index("company_id")
    await _db.due_diligence_notes.create_index("company_id")
    await _db.gst_analysis.create_index("company_id")
    await _db.banking_analysis.create_index("company_id")


async def close_db():
    """Close Motor connection — called at shutdown."""
    global _client
    if _client:
        _client.close()


def get_db() -> AsyncIOMotorDatabase:
    """Return the Motor database instance (FastAPI dependency or direct call)."""
    if _db is None:
        raise RuntimeError("Database not initialised. Call connect_db() first.")
    return _db
