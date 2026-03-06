# Credit AI Platform

An AI-powered Credit Decisioning Engine that automates the preparation of **Credit Appraisal Memos (CAM)** for corporate lending. It ingests company financial documents, runs AI-driven research and risk analysis, and generates professional Word/PDF CAM reports — all through a modern React dashboard.

---

## Features

- **Document Ingestion** — Upload PDFs (balance sheets, P&L, GST returns, bank statements, audit reports). Automatically extracts structured financial data using PyMuPDF, pdfplumber, Tesseract OCR, and LLM-based extraction.
- **AI Research Agent** — Automated company research via Grok (OpenRouter): news, litigation, regulatory penalties, sector risk, MCA/RBI/SEBI analysis.
- **Risk Scoring** — Five Cs evaluation (Character, Capacity, Capital, Collateral, Conditions) combined with an XGBoost ML model. SHAP explainability for every prediction.
- **GST & Banking Analysis** — Automated GST ITC reconciliation, circular trading detection, bank statement health scoring, cheque return analysis.
- **AI Insights** — LLM-generated insights combining financials, risk scores, research findings, and regulatory flags.
- **CAM Report Generation** — Professional Word (.docx) and PDF reports with 9 sections: Executive Summary, Company Profile, Financial Analysis, GST/Banking, Industry Analysis, Research & Due Diligence, Risk Assessment, Regulatory, and Recommendation.
- **Due Diligence Notes** — Credit officers can add qualitative notes categorized by risk type.
- **Interactive Dashboard** — Risk gauge, Five Cs radar chart, financial trend charts, litigation alerts, and news sentiment feed.

---

## Architecture

```
credit-ai/
├── backend/                          # FastAPI + Python backend
│   ├── app/
│   │   ├── api/routes/               # REST API endpoints
│   │   │   ├── analysis.py           #   Companies + analysis
│   │   │   ├── documents.py          #   Document upload + processing
│   │   │   ├── research.py           #   AI research pipeline
│   │   │   ├── risk.py               #   Risk score computation
│   │   │   ├── cam.py                #   CAM report generation
│   │   │   └── due_diligence.py      #   Due diligence notes
│   │   ├── models/
│   │   │   ├── database.py           #   MongoDB (Motor async) connection
│   │   │   ├── orm.py                #   Document factory functions
│   │   │   └── schemas.py            #   Pydantic request/response models
│   │   ├── services/
│   │   │   ├── document_intelligence.py  #  PDF/OCR parsing + LLM extraction
│   │   │   ├── document_parser.py        #  Regex-based document detection
│   │   │   ├── ocr_processor.py          #  Tesseract OCR for scanned PDFs
│   │   │   ├── financial_extractor.py    #  Regex financial line extraction
│   │   │   ├── data_cleaner.py           #  Data normalization & validation
│   │   │   ├── openai_research.py        #  Grok-powered company research
│   │   │   ├── llm_summarizer.py         #  LLM summarization (news, litigation, exec summary)
│   │   │   ├── risk_scorer.py            #  Five Cs + ML risk scoring
│   │   │   ├── cam_generator.py          #  Word + PDF report generation
│   │   │   ├── gst_analyzer.py           #  GST compliance analysis
│   │   │   ├── bank_statement_analyzer.py#  Banking health analysis
│   │   │   ├── news_crawler.py           #  SerpAPI/NewsAPI aggregation
│   │   │   ├── litigation_checker.py     #  Legal dispute search
│   │   │   ├── sector_risk_analyzer.py   #  Industry-level risk scoring
│   │   │   └── mca_ecourts_checker.py    #  MCA/eCourts lookup
│   │   ├── pipelines/
│   │   │   ├── feature_engineering.py    #  20-feature ML input builder
│   │   │   ├── model_training.py         #  XGBoost training + synthetic data
│   │   │   ├── prediction_service.py     #  Load model & predict risk score
│   │   │   └── explainability.py         #  SHAP feature explanations
│   │   ├── config.py                 #   Pydantic settings (.env)
│   │   └── main.py                   #   FastAPI app entry point
│   ├── models/                       # Persisted ML models (.pkl)
│   └── requirements.txt
├── frontend/                         # React + Vite frontend
│   ├── src/
│   │   ├── pages/
│   │   │   ├── UploadPage.jsx        #   Document upload + company registration
│   │   │   ├── RiskDashboard.jsx     #   Main dashboard with KPIs & charts
│   │   │   ├── AIInsights.jsx        #   AI-generated insights & risk flags
│   │   │   ├── DueDiligence.jsx      #   Credit officer notes
│   │   │   └── CAMReport.jsx         #   CAM preview & download
│   │   ├── components/
│   │   │   ├── Sidebar.jsx           #   Navigation sidebar
│   │   │   ├── ScoreGauge.jsx        #   Circular risk score gauge
│   │   │   ├── FiveCsChart.jsx       #   Radar chart (Five Cs)
│   │   │   ├── FinancialChart.jsx    #   Bar chart (revenue/EBITDA/profit)
│   │   │   ├── LitigationCard.jsx    #   Litigation alerts panel
│   │   │   └── NewsSentiment.jsx     #   News sentiment feed
│   │   ├── context/
│   │   │   └── CompanyContext.jsx    #   Global company state
│   │   ├── services/
│   │   │   └── api.js               #   Axios API client
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css                #   Tailwind + custom styles
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── scripts/
│   └── train_model.py               # Train XGBoost risk model
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, Vite 5, Tailwind CSS, Recharts, Lucide Icons, React Router |
| **Backend** | Python 3.12, FastAPI, Motor 3.6 (async MongoDB), Pydantic 2.9 |
| **Database** | MongoDB (Docker or local) |
| **LLM — Ingestion** | OpenRouter (`google/gemini-2.0-flash-001`) → Gemini fallback (`gemini-2.5-flash-lite`) |
| **LLM — Research** | OpenRouter (`x-ai/grok-4.1-fast`) |
| **LLM — Summarization** | OpenRouter (`anthropic/claude-3.5-sonnet`) → Gemini fallback (`gemini-2.5-flash-lite`) |
| **ML/AI** | XGBoost, Scikit-learn, SHAP |
| **Document Parsing** | PyMuPDF (fitz), pdfplumber, Tesseract OCR |
| **Reports** | python-docx (Word), fpdf2 (PDF) |
| **DevOps** | Docker, Docker Compose |

---

## LLM Fallback Strategy

All LLM calls use a **primary → fallback** pattern to ensure reliability:

| Pipeline Stage | Primary (OpenRouter) | Fallback (Google Gemini API) |
|---|---|---|
| Document Ingestion | `google/gemini-2.0-flash-001` | `gemini-2.5-flash-lite` |
| Research | `x-ai/grok-4.1-fast` | — |
| Memo & Summarization | `anthropic/claude-3.5-sonnet` | `gemini-2.5-flash-lite` |

If OpenRouter fails (402 credit limit, timeout, or any error), the system automatically retries with the native Google Gemini API. This ensures the platform keeps working even when OpenRouter credits are low.

---

## Prerequisites

- **Python 3.12+**
- **Node.js 18+** and npm
- **MongoDB** (via Docker or local install)
- **Tesseract OCR** — install and add to PATH ([download](https://github.com/UB-Mannheim/tesseract/wiki))

### API Keys Required

| Key | Purpose | Get it from |
|-----|---------|-------------|
| `OPENROUTER_API_KEY` | LLM calls (Grok, Claude, Gemini via OpenRouter) | [openrouter.ai](https://openrouter.ai/) |
| `GEMINI_API_KEY` | Fallback LLM (native Google API, free tier) | [aistudio.google.com](https://aistudio.google.com/apikey) |
| `SERPAPI_KEY` | News search (optional) | [serpapi.com](https://serpapi.com/) |
| `NEWSAPI_KEY` | News aggregation (optional) | [newsapi.org](https://newsapi.org/) |

---

## Quick Start

### 1. Clone & Configure

```bash
git clone <repo-url>
cd credit-ai
cp .env.example .env
```

Edit `.env` with your actual API keys:
```env
MONGO_URL=mongodb://localhost:27017/credit_ai
MONGO_DB_NAME=credit_ai
OPENROUTER_API_KEY=sk-or-v1-...
GEMINI_API_KEY=AIza...
SERPAPI_KEY=your_serpapi_key
NEWSAPI_KEY=your_newsapi_key
```

### 2. Start MongoDB

```bash
docker run -d --name mongo-local -p 27017:27017 mongo:7
```

### 3. Backend Setup

```bash
cd backend
python -m venv .venv

# Activate virtual environment
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac

pip install -r requirements.txt

# Train the ML risk model (generates synthetic data + XGBoost model)
python ../scripts/train_model.py

# Start the API server
uvicorn app.main:app --reload --port 8000
```

The API will be available at **http://localhost:8000** with Swagger docs at **http://localhost:8000/docs**.

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at **http://localhost:5173**.

### 5. Run with Docker (Alternative)

```bash
docker-compose up --build
```

This starts MongoDB, Backend (port 8000), and Frontend (port 5173) together.

---

## How to Use

### Step 1: Upload Documents

1. Open the app at **http://localhost:5173**
2. Go to the **Upload** page from the sidebar
3. Enter company details (name, CIN, sector, industry)
4. Upload financial documents — supported types:
   - Balance Sheets, Profit & Loss statements
   - GST Returns (GSTR-1, GSTR-2A, GSTR-3B)
   - Bank Statements
   - Audit Reports, ITR, CMA Data
   - Annual Reports, Credit Rating reports
5. The system automatically extracts and structures financial data using AI

### Step 2: Run Research

1. Navigate to the **Risk Dashboard** or **AI Insights** page
2. Click the **Run Research** button (accessible from the research section)
3. The AI agent researches the company: news, litigation, regulatory actions, sector analysis
4. Results are saved to the database for future reference

### Step 3: Compute Risk Score

1. Go to **Risk Dashboard**
2. The system computes a risk score (0–100) using:
   - Five Cs of Credit framework
   - XGBoost ML model trained on financial features
   - SHAP explainability
3. View the score, grade (AAA–D), and detailed breakdown

### Step 4: Review AI Insights

1. Go to the **AI Insights** page
2. View categorized insights: risks, positives, anomalies
3. Insights are derived from financials, risk score, research data, and regulatory findings

### Step 5: Add Due Diligence Notes

1. Go to **Due Diligence** page
2. Add qualitative notes as a credit officer
3. Categorize notes by type: financial, legal, operational, market, management, compliance, general

### Step 6: Generate CAM Report

1. Go to the **CAM Report** page
2. Click **Generate CAM**
3. Download as **Word (.docx)** or **PDF** format
4. Report includes 9 sections covering the full credit appraisal

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/companies` | Register a new company |
| `GET` | `/api/v1/companies` | List all companies |
| `GET` | `/api/v1/companies/{id}` | Get company details |
| `POST` | `/api/v1/upload-documents` | Upload documents (multipart form) |
| `GET` | `/api/v1/documents/{company_id}` | List documents for a company |
| `GET` | `/api/v1/documents-status/{company_id}` | Check document processing status |
| `GET` | `/api/v1/company-analysis/{id}` | Full analysis (financials + risk + news + litigation) |
| `POST` | `/api/v1/risk-score` | Compute a new risk score |
| `GET` | `/api/v1/risk-score/{id}` | Get latest risk score |
| `POST` | `/api/v1/research` | Run AI research pipeline |
| `GET` | `/api/v1/research/news/{name}` | Search news for a company |
| `GET` | `/api/v1/research/litigation/{name}` | Search litigation for a company |
| `GET` | `/api/v1/research/sector/{sector}` | Analyze sector risk |
| `POST` | `/api/v1/generate-cam` | Generate CAM report |
| `GET` | `/api/v1/cam-reports/{company_id}` | List CAM reports |
| `GET` | `/api/v1/cam-report/download/{id}` | Download CAM (Word/PDF) |
| `POST` | `/api/v1/due-diligence-notes` | Add a due diligence note |
| `GET` | `/api/v1/due-diligence-notes/{company_id}` | List notes for a company |
| `DELETE` | `/api/v1/due-diligence-notes/{id}` | Delete a note |

Full interactive docs: **http://localhost:8000/docs**

---

## Project Modules

### Document Intelligence (`document_intelligence.py`)
- PyMuPDF for digital PDF text extraction
- pdfplumber for table extraction
- Tesseract OCR fallback for scanned documents
- LLM-based structured financial data extraction (revenue, assets, liabilities, GST, banking)
- Document type auto-detection (balance sheet, P&L, GST return, bank statement, etc.)

### AI Research Agent (`openai_research.py`)
- Company research: news, fraud, regulatory penalties, lawsuits, insolvency, credit ratings
- Regulatory research: RBI actions, MCA filings, SEBI orders, eCourts data
- Sector risk analysis with industry benchmarking

### LLM Summarizer (`llm_summarizer.py`)
- News summarization for credit context
- Litigation risk assessment
- Executive summary generation for CAM reports
- Risk score explanation in plain language
- Due diligence impact assessment

### Risk Scoring Engine (`risk_scorer.py`)
- Five Cs of Credit: Character, Capacity, Capital, Collateral, Conditions
- XGBoost regression model with 20 engineered features
- SHAP explainability for transparent decision-making
- Risk grading: AAA, AA, A, BBB, BB, B, CCC, CC, C, D
- Loan recommendation: amount, rate, tenure

### CAM Report Generator (`cam_generator.py`)
- Professional Word documents (python-docx)
- PDF generation (fpdf2)
- 9-section comprehensive report format
- Financial tables, risk metrics, charts data

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGO_URL` | MongoDB connection string | `mongodb://localhost:27017/credit_ai` |
| `MONGO_DB_NAME` | Database name | `credit_ai` |
| `OPENROUTER_API_KEY` | OpenRouter API key for LLM calls | — |
| `OPENROUTER_BASE_URL` | OpenRouter base URL | `https://openrouter.ai/api/v1` |
| `GEMINI_API_KEY` | Google Gemini API key (fallback) | — |
| `MODEL_INGESTION` | Model for document extraction | `google/gemini-2.0-flash-001` |
| `MODEL_RESEARCH` | Model for research | `x-ai/grok-4.1-fast` |
| `MODEL_MEMO` | Model for summarization | `anthropic/claude-3.5-sonnet` |
| `MODEL_FALLBACK` | Fallback model (native Gemini) | `gemini-2.5-flash-lite` |
| `SERPAPI_KEY` | SerpAPI key for news search | — |
| `NEWSAPI_KEY` | NewsAPI key | — |
| `UPLOAD_DIR` | File upload directory | `./uploads` |
| `REPORTS_DIR` | Generated reports directory | `./reports` |
| `ALLOWED_ORIGINS` | CORS allowed origins | `http://localhost:5173` |

---

## License

Proprietary — Internal Use Only.
