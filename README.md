# Credit AI Platform

> **Intelli-Credit Challenge** — AI-powered Credit Decisioning Engine that automates the preparation of **Credit Appraisal Memos (CAM)** for corporate lending.

The platform ingests company financial documents, runs AI-driven research across multiple data sources, computes risk scores using a transparent Five Cs model with ML augmentation, and generates professional 9-section CAM reports — all through an intuitive web interface.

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

| Feature | Description |
|---------|-------------|
| **Document Ingestion** | Upload PDF financial statements, GST returns, bank statements, and ITRs. Extraction via PyMuPDF + pdfplumber with Tesseract OCR fallback for scanned documents. LLM + regex merge for robust field extraction. |
| **AI-Powered Data Extraction** | LLM-driven extraction of financial line items, GST data, bank transaction summaries, and automatic document type classification. Derived financial fields (EBITDA, D/E ratio, DSCR, etc.) computed automatically. |
| **External Research** | **Google News RSS** (primary, free, no API key needed) + SerpAPI/NewsAPI (secondary) for news. Keyword-based litigation detection. Sector risk analysis with LLM-generated executive summaries. |
| **Risk Scoring** | Transparent Five Cs scoring (Character, Capacity, Capital, Collateral, Conditions) with DSCR-based loan limits, interest rate mapping, and explainable decision rationale with **source labels** (e.g. "found in secondary research"). |
| **CAM Report Generation** | 9-section professional CAM in Word (.docx) and PDF — Executive Summary, Company Profile, Financial Analysis, GST & Banking, Sector Analysis, Risk Assessment, Research & Due Diligence, Regulatory Review, Lending Recommendation. |
| **Due Diligence Notes** | Credit officers add qualitative notes to supplement AI findings, included in CAM reports. |
| **Real-time Dashboard** | Risk score gauge, Five Cs radar chart, financial bar charts, litigation alerts, and news sentiment feed. |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Frontend (React + Vite + Tailwind)              │
│                           Port 5173                                │
├─────────────────────────────────────────────────────────────────────┤
│                        Nginx Reverse Proxy                         │
│                 SPA routing + /api → backend:8000                  │
├─────────────────────────────────────────────────────────────────────┤
│                       Backend API (FastAPI)                        │
│                     Port 8000 │ Python 3.12                        │
│                                                                    │
│  ┌──────────────┐  ┌───────────────┐  ┌────────────────────────┐  │
│  │  Document     │  │  Research     │  │  Risk Scorer           │  │
│  │  Processor    │  │  Pipeline     │  │  Five Cs + ML + SHAP   │  │
│  │  (LLM+Regex) │  │  (RSS+API)    │  │  DSCR loan limits      │  │
│  └──────┬───────┘  └──────┬────────┘  └──────────┬─────────────┘  │
│         │                 │                       │                │
│  ┌──────▼─────────────────▼───────────────────────▼─────────────┐  │
│  │                 LLM Layer (OpenRouter → Gemini)              │  │
│  │          google/gemini-2.0-flash-001 (all tasks)             │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │          CAM Generator (python-docx + fpdf2)                 │  │
│  │  9-section report │ Compact formatting │ Word + PDF          │  │
│  └──────────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────────┤
│                MongoDB 7 │ Port 27017 │ Motor 3.6 async            │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
credit-ai/
├── backend/                             # FastAPI application
│   ├── app/
│   │   ├── main.py                      # App entry, CORS, lifespan
│   │   ├── config.py                    # Pydantic Settings (.env)
│   │   ├── api/routes/
│   │   │   ├── documents.py             # /upload-documents, /documents
│   │   │   ├── analysis.py              # /companies, /company-analysis
│   │   │   ├── risk.py                  # /risk-score
│   │   │   ├── research.py              # /research (RSS + API)
│   │   │   ├── cam.py                   # /generate-cam, /cam-reports
│   │   │   └── due_diligence.py         # /due-diligence-notes
│   │   ├── models/
│   │   │   ├── database.py              # Motor async MongoDB
│   │   │   └── schemas.py               # Pydantic schemas
│   │   ├── services/
│   │   │   ├── document_processor.py    # LLM-driven document extraction
│   │   │   ├── document_parser.py       # PyMuPDF + pdfplumber
│   │   │   ├── ocr_processor.py         # Tesseract OCR
│   │   │   ├── financial_extractor.py   # Regex + table parsing
│   │   │   ├── data_cleaner.py          # Normalisation & validation
│   │   │   ├── bank_statement_analyzer.py
│   │   │   ├── gst_analyzer.py          # GST return analysis
│   │   │   ├── news_collector.py        # Google News RSS collector
│   │   │   ├── news_crawler.py          # SerpAPI + NewsAPI
│   │   │   ├── litigation_checker.py    # Legal dispute discovery
│   │   │   ├── mca_ecourts_checker.py   # MCA + eCourts lookup
│   │   │   ├── sector_risk_analyzer.py  # Industry risk scoring
│   │   │   ├── openai_research.py       # LLM research engine
│   │   │   ├── llm_summarizer.py        # LLM summaries
│   │   │   ├── risk_scorer.py           # Five Cs + ML risk scoring
│   │   │   └── cam_generator.py         # 9-section Word/PDF CAM
│   │   └── pipelines/
│   │       ├── feature_engineering.py   # 20-feature ML builder
│   │       ├── model_training.py        # XGBoost training
│   │       ├── prediction_service.py    # Model inference
│   │       └── explainability.py        # SHAP explanations
│   ├── models/                          # Saved ML models (.pkl)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/                            # React + Vite application
│   ├── src/
│   │   ├── pages/
│   │   │   ├── UploadPage.jsx
│   │   │   ├── RiskDashboard.jsx
│   │   │   ├── AIInsights.jsx
│   │   │   ├── DueDiligence.jsx
│   │   │   └── CAMReport.jsx
│   │   ├── components/
│   │   │   ├── Sidebar.jsx
│   │   │   ├── ScoreGauge.jsx
│   │   │   ├── FiveCsChart.jsx
│   │   │   ├── FinancialChart.jsx
│   │   │   ├── LitigationCard.jsx
│   │   │   └── NewsSentiment.jsx
│   │   ├── services/api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   ├── .dockerignore
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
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
| **LLM** | OpenRouter API → Google Gemini fallback (`gemini-2.0-flash-001` for all tasks) |
| **ML / AI** | XGBoost 2.1, Scikit-learn 1.5, SHAP 0.46, NumPy, Pandas |
| **Document Processing** | PyMuPDF 1.24, pdfplumber 0.11, Tesseract OCR, python-docx |
| **News & Research** | Google News RSS (feedparser), SerpAPI, NewsAPI |
| **Vector Search** | FAISS |
| **Report Generation** | python-docx (Word), fpdf2 (PDF) |
| **DevOps** | Docker, Docker Compose, BuildKit pip cache |
| **DB Admin** | Mongo Express (port 8081) |

---

## Prerequisites

- **Docker & Docker Compose** (recommended) — or Python 3.12+ and Node.js 18+
- **API Keys** (at least one LLM provider required):

| Key | Required | Source |
|-----|----------|--------|
| OpenRouter API Key | Yes (primary LLM) | [openrouter.ai](https://openrouter.ai/) |
| Google Gemini API Key | Recommended (fallback) | [aistudio.google.com](https://aistudio.google.com/apikey) |
| SerpAPI Key | Optional (secondary news) | [serpapi.com](https://serpapi.com/) |
| NewsAPI Key | Optional (secondary news) | [newsapi.org](https://newsapi.org/) |

> **Note:** Google News RSS is the primary news source and requires **no API key**. SerpAPI and NewsAPI are secondary sources used only when RSS results are insufficient.

---

## Getting Started

### 1. Run with Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd credit-ai

# Configure environment
cp .env.example .env
# Edit .env and add your API keys

# Build and start all services
docker compose up --build
```

> The backend Dockerfile uses Docker BuildKit pip caching, so rebuilds after dependency changes are fast.

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:5173 | React web application |
| **Backend API** | http://localhost:8000 | FastAPI REST server |
| **API Docs** | http://localhost:8000/docs | Swagger interactive docs |
| **Mongo Express** | http://localhost:8081 | MongoDB admin UI |
| **MongoDB** | localhost:27017 | Database (internal) |

```bash
# Stop all services
docker compose down

# Reset all data (removes DB volumes)
docker compose down -v
```

### 2. Run Locally (Development)

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate (Windows PowerShell)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set PYTHONPATH (Windows PowerShell)
$env:PYTHONPATH = (Get-Location).Path

# Start server with hot-reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> MongoDB must be running on port 27017. Quick start:
> ```bash
> docker compose up db -d
> ```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend available at http://localhost:5173.

#### Train ML Model (Optional)

```bash
cd backend
python -m app.pipelines.model_training
```

Generates synthetic data and saves the XGBoost model to `backend/models/risk_model.pkl`.

---

## Environment Variables

Create a `.env` file in the project root:

```env
# MongoDB
MONGO_URL=mongodb://localhost:27017/credit_ai
MONGO_DB_NAME=credit_ai

# OpenRouter (Primary LLM)
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Google Gemini (Fallback LLM)
GEMINI_API_KEY=your-gemini-api-key-here

# LLM Model Assignments (all default to Gemini Flash)
MODEL_INGESTION=google/gemini-2.0-flash-001
MODEL_RESEARCH=google/gemini-2.0-flash-001
MODEL_MEMO=google/gemini-2.0-flash-001
MODEL_FALLBACK=gemini-2.0-flash

# External APIs (optional — Google News RSS is primary)
SERPAPI_KEY=your-serpapi-key
NEWSAPI_KEY=your-newsapi-key

# Storage
UPLOAD_DIR=./uploads
REPORTS_DIR=./reports

# CORS
ALLOWED_ORIGINS=http://localhost:5173

# App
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
| `GET` | `/company-analysis/{company_id}` | Full analysis (financials, documents, etc.) |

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

> Interactive API Docs: http://localhost:8000/docs (Swagger UI)

---

## Core Modules

### 1. Document Processor

Intelligent document ingestion pipeline:

- **PDF Parsing** — PyMuPDF for text extraction, pdfplumber for table extraction
- **OCR** — Tesseract for scanned/image-based documents
- **LLM + Regex Merge** — LLM extracts structured financial data; regex provides fallback; best non-null values from both are merged
- **Derived Fields** — Automatically computes EBITDA, DSCR, debt-equity ratio, net profit margin, ROE, ROA, ICR from raw line items
- **Data Cleaning** — Currency normalisation, validation, anomaly detection

### 2. Research Pipeline

Multi-source external research:

- **Google News RSS** (primary) — Free, no API key needed. Collects company news, promoter news, and sector news via `feedparser`. Includes keyword-based litigation detection from headlines.
- **SerpAPI + NewsAPI** (secondary) — Activated when RSS results are insufficient or for deeper searches.
- **Litigation Checker** — Searches for legal disputes, NCLT cases, enforcement actions
- **MCA/eCourts Checker** — Ministry of Corporate Affairs and eCourts data
- **Sector Risk Analyzer** — Industry-level risk scoring with growth outlook and cyclicality
- **LLM Summarizer** — Generates executive summaries and risk explanations from research data

### 3. Risk Scoring Engine

Transparent, explainable credit scoring:

- **Five Cs Evaluation** — Character (litigation, regulatory), Capacity (DSCR, ICR, profitability), Capital (debt-equity, net worth), Collateral (asset coverage), Conditions (sector risk, economic outlook)
- **Decision Logic** — DSCR-based loan limit calculation, interest rate mapping by credit grade (AAA: 8%, AA: 9.5%, ... D: reject)
- **Source Labels** — Every risk factor includes its data source (e.g. "high litigation risk found in secondary research")
- **ML Augmentation** — XGBoost model on 20 engineered features, SHAP explainability
- **Output** — Score (0–100), grade (AAA–D), decision (approve/conditional/reject), loan amount, rate, tenure, and full decision explanation

### 4. CAM Report Generator

Professional 9-section Credit Appraisal Memo:

1. **Executive Summary** — AI-generated overview of company health and recommendation
2. **Company Profile** — Name, CIN, industry, sector, promoters
3. **Financial Analysis** — Key metrics (Revenue, EBITDA, Net Profit, Total Assets, Equity) + Key ratios (Current, D/E, ICR, NPM, ROE, ROA)
4. **GST & Banking Analysis** — ITC mismatch, circular trading risk, banking health score, cheque returns
5. **Industry & Sector Analysis** — Base risk, adjusted risk, growth outlook, cyclicality
6. **Risk Assessment** — Five Cs scores, risk explanation, decision rationale, loan limit methodology
7. **Research & Due Diligence** — Litigation table, news with sentiment, credit officer notes
8. **Regulatory & Compliance** — MCA filings, eCourts, credit bureau
9. **Lending Recommendation** — Decision explanation, loan amount, interest rate, tenure

Both Word (.docx) and PDF formats with compact spacing and professional formatting.

---

## Usage Guide

### Step 1: Upload Documents

Navigate to the **Upload** page. Enter company name and details, then upload PDF documents (financial statements, GST returns, bank statements, ITRs).

The system will:
1. Extract text and tables from all PDFs
2. Classify each document type automatically
3. Extract structured financial data using LLM + regex
4. Compute derived financial ratios
5. Store everything in MongoDB

### Step 2: View Risk Dashboard

Go to the **Risk Dashboard** to see:
- Overall risk score with credit grade
- Five Cs radar chart breakdown
- Financial trends (revenue, EBITDA, profit)
- Litigation alerts and news sentiment

### Step 3: Review AI Insights

The **AI Insights** page shows:
- Key financial risks and strengths
- Sector-level risks and opportunities
- Executive summary from external research
- Regulatory observations

### Step 4: Add Due Diligence Notes

Credit officers add qualitative observations on the **Due Diligence** page.

### Step 5: Generate CAM Report

Click **Generate CAM** to produce the full 9-section Credit Appraisal Memo. Download in Word or PDF format.

---

## LLM Provider Strategy

Dual-provider fallback architecture:

1. **Primary: OpenRouter** — Routes to `google/gemini-2.0-flash-001` for all tasks (ingestion, research, memo generation)
2. **Fallback: Google Gemini** — If OpenRouter fails (credits exhausted, rate limits), automatically falls back to `gemini-2.0-flash` via the native Google Gemini API (1500 requests/day on free tier)

Each LLM call includes:
- Automatic provider failover (OpenRouter → Gemini)
- Retry with exponential backoff on rate limit (429) errors
- Graceful degradation — pages load with database data even when all LLM providers are unavailable

---

## License

Proprietary — Internal Use Only.
