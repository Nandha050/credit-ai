# Credit AI Platform

AI-powered Credit Decisioning Engine that automates the preparation of **Credit Appraisal Memos (CAM)** for corporate lending. The platform ingests company financial documents, runs AI-driven research, computes risk scores using ML models, and generates professional CAM reports — all through an intuitive web interface.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Getting Started](#getting-started)
  - [Docker (Recommended)](#1-run-with-docker-recommended)
  - [Local Development](#2-run-locally-development)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
- [Core Modules](#core-modules)
- [Usage Guide](#usage-guide)
- [LLM Provider Strategy](#llm-provider-strategy)
- [License](#license)

---

## Features

- **Document Ingestion** — Upload PDF financial statements, GST returns, bank statements, and ITRs. Automatic text extraction via PyMuPDF + pdfplumber with Tesseract OCR fallback for scanned documents.
- **AI-Powered Data Extraction** — LLM-driven extraction of financial line items, GST data, bank transaction summaries, and document type classification.
- **External Research** — Automated news aggregation (SerpAPI + NewsAPI), litigation checks, and sector risk analysis with LLM-generated executive summaries.
- **Risk Scoring** — Dual-engine risk assessment combining Five Cs evaluation (Character, Capacity, Capital, Collateral, Conditions) with XGBoost ML predictions and SHAP explainability.
- **CAM Report Generation** — One-click generation of professional Credit Appraisal Memos in Word (.docx) and PDF formats with full financial analysis, industry context, and risk recommendations.
- **Due Diligence Notes** — Credit officers can add qualitative notes and observations to supplement AI findings.
- **Real-time Dashboard** — Interactive risk dashboard with score gauge, Five Cs radar chart, financial charts, litigation alerts, and news sentiment feed.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                        │
│                    Port 5173 │ Vite + Tailwind                 │
├─────────────────────────────────────────────────────────────────┤
│                      Nginx Reverse Proxy                       │
├─────────────────────────────────────────────────────────────────┤
│                      Backend API (FastAPI)                      │
│                    Port 8000 │ Python 3.12                     │
│  ┌──────────┐ ┌───────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Document  │ │ Research  │ │   Risk   │ │  CAM Generator   │ │
│  │ Processor │ │  Agent    │ │  Scorer  │ │  (Word + PDF)    │ │
│  └────┬─────┘ └─────┬─────┘ └────┬─────┘ └────────┬─────────┘ │
│       │             │            │                 │           │
│  ┌────▼─────────────▼────────────▼─────────────────▼─────────┐ │
│  │              LLM Layer (OpenRouter + Gemini)               │ │
│  │      Primary: OpenRouter │ Fallback: Google Gemini         │ │
│  └───────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│              MongoDB 7  │  Port 27017  │  Database              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
credit-ai/
├── backend/                           # FastAPI application
│   ├── app/
│   │   ├── main.py                    # App entry point, CORS, lifespan
│   │   ├── config.py                  # Pydantic Settings (.env loader)
│   │   ├── api/routes/                # REST API endpoints
│   │   │   ├── documents.py           #   /upload-documents, /documents
│   │   │   ├── analysis.py            #   /companies, /company-analysis
│   │   │   ├── risk.py                #   /risk-score
│   │   │   ├── research.py            #   /research
│   │   │   ├── cam.py                 #   /generate-cam, /cam-reports
│   │   │   └── due_diligence.py       #   /due-diligence-notes
│   │   ├── models/
│   │   │   ├── database.py            # Motor async MongoDB connection
│   │   │   └── schemas.py             # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── document_processor.py  # LLM-driven document intelligence
│   │   │   ├── document_parser.py     # PyMuPDF + pdfplumber extraction
│   │   │   ├── ocr_processor.py       # Tesseract OCR for scanned pages
│   │   │   ├── financial_extractor.py # Regex + table financial parsing
│   │   │   ├── data_cleaner.py        # Data normalisation & validation
│   │   │   ├── bank_statement_analyzer.py # Bank statement analysis
│   │   │   ├── gst_analyzer.py        # GST return analysis
│   │   │   ├── news_crawler.py        # SerpAPI + NewsAPI aggregation
│   │   │   ├── litigation_checker.py  # Legal dispute discovery
│   │   │   ├── mca_ecourts_checker.py # MCA + eCourts lookup
│   │   │   ├── sector_risk_analyzer.py# Industry-level risk scoring
│   │   │   ├── openai_research.py     # LLM research engine
│   │   │   ├── llm_summarizer.py      # LLM summaries & explanations
│   │   │   ├── risk_scorer.py         # Five Cs + ML risk evaluation
│   │   │   └── cam_generator.py       # Word/PDF report generation
│   │   └── pipelines/
│   │       ├── feature_engineering.py # 20-feature ML input builder
│   │       ├── model_training.py      # XGBoost training pipeline
│   │       ├── prediction_service.py  # Model loading & inference
│   │       └── explainability.py      # SHAP feature explanations
│   ├── models/                        # Persisted ML models (.pkl)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                          # React + Vite application
│   ├── src/
│   │   ├── pages/
│   │   │   ├── UploadPage.jsx         # Document upload + company info
│   │   │   ├── RiskDashboard.jsx      # Main dashboard with all metrics
│   │   │   ├── AIInsights.jsx         # AI-generated insights & analysis
│   │   │   ├── DueDiligence.jsx       # Officer qualitative notes
│   │   │   └── CAMReport.jsx          # Preview & download CAM report
│   │   ├── components/
│   │   │   ├── Sidebar.jsx            # Navigation sidebar
│   │   │   ├── ScoreGauge.jsx         # Circular risk score gauge
│   │   │   ├── FiveCsChart.jsx        # Radar chart (Five Cs)
│   │   │   ├── FinancialChart.jsx     # Bar chart (revenue/EBITDA/profit)
│   │   │   ├── LitigationCard.jsx     # Litigation alerts panel
│   │   │   └── NewsSentiment.jsx      # News sentiment feed
│   │   ├── services/
│   │   │   └── api.js                 # Axios API client
│   │   ├── App.jsx                    # Router + layout
│   │   ├── main.jsx                   # React DOM entry
│   │   └── index.css                  # Tailwind + custom styles
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml                 # Full stack orchestration
├── .env.example                       # Environment variable template
├── .gitignore
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, Recharts, React Router 6, React Query, Lucide Icons |
| **Backend** | Python 3.12, FastAPI 0.115, Pydantic 2.9, Uvicorn |
| **Database** | MongoDB 7 (Motor 3.6 async driver) |
| **LLM (Primary)** | OpenRouter API (Gemini Flash, Grok, Claude Sonnet) via OpenAI SDK |
| **LLM (Fallback)** | Google Gemini API (gemini-2.0-flash) via google-generativeai |
| **ML / AI** | XGBoost 2.1, Scikit-learn 1.5, SHAP 0.46, NumPy, Pandas |
| **Document Processing** | PyMuPDF 1.24, pdfplumber 0.11, Tesseract OCR, python-docx |
| **Web Research** | SerpAPI, NewsAPI, BeautifulSoup 4 |
| **Vector Search** | FAISS |
| **Report Generation** | python-docx, fpdf2 |
| **DevOps** | Docker, Docker Compose |
| **DB Admin** | Mongo Express (port 8081) |

---

## Prerequisites

- **Docker & Docker Compose** (recommended) — or Python 3.12+ and Node.js 18+
- **API Keys** (at least one LLM provider required):
  - [OpenRouter API Key](https://openrouter.ai/) — primary LLM provider
  - [Google Gemini API Key](https://aistudio.google.com/apikey) — fallback LLM provider (free tier: 1500 req/day)
  - [SerpAPI Key](https://serpapi.com/) — for news and search aggregation
  - [NewsAPI Key](https://newsapi.org/) — for news article search
- **Tesseract OCR** (only for local dev) — install from [GitHub](https://github.com/tesseract-ocr/tesseract)

---

## Getting Started

### 1. Run with Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd credit-ai

# Configure environment
cp .env.example .env
# Edit .env and add your API keys (see Environment Variables section)

# Build and start all services
docker-compose up --build
```

This starts four services:

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:5173 | React web application |
| **Backend API** | http://localhost:8000 | FastAPI REST server |
| **API Docs** | http://localhost:8000/docs | Swagger interactive docs |
| **Mongo Express** | http://localhost:8081 | MongoDB admin interface |
| **MongoDB** | localhost:27017 | Database (internal) |

To stop all services:

```bash
docker-compose down
```

To reset all data (removes database volumes):

```bash
docker-compose down -v
```

### 2. Run Locally (Development)

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set environment (Windows PowerShell)
$env:PYTHONPATH = (Get-Location).Path

# Start the server (with hot reload)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> **Note:** MongoDB must be running locally on port 27017. You can start just the DB with:
> ```bash
> docker-compose up db -d
> ```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at http://localhost:5173.

#### Train ML Model (Optional)

```bash
cd backend
python -m app.pipelines.model_training
```

This generates synthetic training data and saves the XGBoost model to `backend/models/risk_model.pkl`.

---

## Environment Variables

Create a `.env` file in the project root with these variables:

```env
# ── MongoDB ──────────────────────────────────────────────
MONGO_URL=mongodb://localhost:27017/credit_ai
MONGO_DB_NAME=credit_ai

# ── OpenRouter (Primary LLM) ────────────────────────────
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# ── Google Gemini (Fallback LLM) ────────────────────────
GEMINI_API_KEY=your-gemini-api-key-here

# ── LLM Model Assignments ───────────────────────────────
MODEL_INGESTION=google/gemini-2.0-flash-001
MODEL_RESEARCH=x-ai/grok-4.1-fast
MODEL_MEMO=anthropic/claude-3.5-sonnet
MODEL_FALLBACK=gemini-2.0-flash

# ── External APIs ───────────────────────────────────────
SERPAPI_KEY=your-serpapi-key
NEWSAPI_KEY=your-newsapi-key

# ── Storage ─────────────────────────────────────────────
UPLOAD_DIR=./uploads
REPORTS_DIR=./reports

# ── CORS ────────────────────────────────────────────────
ALLOWED_ORIGINS=http://localhost:5173

# ── App ─────────────────────────────────────────────────
APP_ENV=development
SECRET_KEY=change-me-in-production
```

---

## API Reference

All endpoints are prefixed with `/api/v1`.

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/upload-documents` | Upload company documents (multipart form) |
| `GET` | `/documents/{company_id}` | List all documents for a company |

### Company Analysis

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/companies` | Register a new company for analysis |
| `GET` | `/company-analysis/{company_id}` | Get full analysis (financials, documents, etc.) |

### Risk Scoring

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/risk-score/{company_id}` | Get latest computed risk score |
| `POST` | `/risk-score` | Compute a new risk score |

### Research

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/research` | Run AI research (news, litigation, sector) |
| `GET` | `/research/news/{company_id}` | Get cached news results |
| `GET` | `/research/litigation/{company_id}` | Get cached litigation results |
| `GET` | `/research/sector/{company_id}` | Get cached sector analysis |

### CAM Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/generate-cam` | Generate a Credit Appraisal Memo |
| `GET` | `/cam-reports/{company_id}` | List generated CAM reports |
| `GET` | `/cam-reports/download/{report_id}` | Download a CAM report file |

### Due Diligence

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/due-diligence-notes` | Add a new due diligence note |
| `GET` | `/due-diligence-notes/{company_id}` | List notes for a company |

> **Interactive API Docs:** http://localhost:8000/docs (Swagger UI)

---

## Core Modules

### 1. Document Processor

Handles document upload and intelligent data extraction:

- **PDF Parsing** — PyMuPDF for fast text extraction, pdfplumber for table extraction
- **OCR** — Tesseract for scanned/image-based documents
- **Financial Extraction** — Regex-based extraction of balance sheet and P&L line items
- **LLM Intelligence** — Uses LLM to extract structured financial data, classify document types, analyze GST returns, and parse bank statements
- **Data Cleaning** — Currency normalisation, validation, derived metrics, anomaly detection

### 2. Research Agent

Automated external research for credit assessment:

- **News Crawler** — Aggregates news from SerpAPI and NewsAPI with deduplication
- **Litigation Checker** — Searches for legal disputes, cases, and regulatory actions
- **MCA/eCourts Checker** — Looks up Ministry of Corporate Affairs and eCourts data
- **Sector Risk Analyzer** — Industry-level risk scoring with news sentiment overlay
- **LLM Summarizer** — Generates executive summaries, risk explanations, and due diligence narratives from research data

### 3. Risk Scoring Engine

Dual-engine risk assessment:

- **Five Cs Evaluation** — Scores across Character, Capacity, Capital, Collateral, and Conditions
- **ML Pipeline** — XGBoost model trained on 20 engineered features
- **SHAP Explainability** — Feature-level impact explanations for every prediction
- **Output** — Risk score (0–100), credit grade (AAA–D), recommended loan amount, interest rate, and tenure

### 4. CAM Report Generator

Professional Credit Appraisal Memo creation:

- **Word Document** — python-docx with structured formatting, tables, and charts
- **PDF Export** — fpdf2 for PDF generation
- **Sections Include:** Executive Summary, Company Profile, Financial Analysis (3-year), Industry & Sector Analysis, Risk Assessment, Recommendation with terms

---

## Usage Guide

### Step 1: Upload Documents

Navigate to the **Upload** page. Enter the company name and details, then drag-and-drop or select PDF documents (financial statements, GST returns, bank statements, ITRs).

The system will:
1. Extract text and tables from all uploaded PDFs
2. Classify each document type automatically
3. Extract structured financial data using AI
4. Store everything in the database

### Step 2: View Risk Dashboard

After processing, go to the **Risk Dashboard** to see:
- Overall risk score with credit grade
- Five Cs radar chart breakdown
- Financial trends (revenue, EBITDA, profit)
- Litigation alerts and news sentiment

The dashboard loads data from the database immediately and runs AI research in the background.

### Step 3: Review AI Insights

The **AI Insights** page shows:
- Key financial risks and strengths identified by AI
- Sector-level risks and opportunities
- Executive summary of external research
- Regulatory and compliance observations

### Step 4: Add Due Diligence Notes

Credit officers can add qualitative observations on the **Due Diligence** page to supplement the AI-generated analysis.

### Step 5: Generate CAM Report

Click **Generate CAM** on the **CAM Report** page to create a comprehensive Credit Appraisal Memo. The report compiles all analysis, research, risk scores, and officer notes into a professional document available for download in Word and PDF formats.

---

## LLM Provider Strategy

The platform uses a **dual-provider fallback architecture** for LLM calls:

1. **Primary: OpenRouter** — Routes to best-in-class models (Gemini Flash for ingestion, Grok for research, Claude Sonnet for memo generation)
2. **Fallback: Google Gemini** — If OpenRouter fails (credits exhausted, rate limits), automatically falls back to `gemini-2.0-flash` via the native Google Gemini API (1500 requests/day on free tier)

Each LLM call includes:
- Automatic provider failover (OpenRouter → Gemini)
- Retry with exponential backoff on rate limit (429) errors
- Graceful degradation — pages load with database data even if all LLM providers are unavailable

---

## License

Proprietary — Internal Use Only.
