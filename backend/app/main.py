"""Credit AI Platform — FastAPI Application Entry Point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models.database import init_db
from app.api.routes import documents, analysis, risk, research, cam, due_diligence

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    settings.ensure_dirs()
    await init_db()
    yield


app = FastAPI(
    title="Credit AI Platform",
    description="AI-powered Credit Decisioning Engine for Corporate Lending",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────
PREFIX = settings.API_V1_PREFIX

app.include_router(documents.router,      prefix=PREFIX, tags=["Documents"])
app.include_router(analysis.router,       prefix=PREFIX, tags=["Analysis"])
app.include_router(risk.router,           prefix=PREFIX, tags=["Risk"])
app.include_router(research.router,       prefix=PREFIX, tags=["Research"])
app.include_router(cam.router,            prefix=PREFIX, tags=["CAM Reports"])
app.include_router(due_diligence.router,  prefix=PREFIX, tags=["Due Diligence"])


@app.get("/health")
async def health():
    return {"status": "healthy", "version": "1.0.0"}
