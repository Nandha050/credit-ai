# Credit AI Platform

AI-powered Credit Decisioning Engine that automates the preparation of Comprehensive Credit Appraisal Memos (CAM) for corporate lending.

## Architecture

```
credit-ai/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── api/routes/         # REST API endpoints
│   │   │   ├── documents.py    #   POST /upload-documents, GET /documents
│   │   │   ├── analysis.py     #   POST /companies, GET /company-analysis
│   │   │   ├── risk.py         #   GET/POST /risk-score
│   │   │   ├── research.py     #   POST /research, GET /research/*
│   │   │   ├── cam.py          #   POST /generate-cam, GET /cam-reports
│   │   │   └── due_diligence.py#   CRUD /due-diligence-notes
│   │   ├── models/
│   │   │   ├── database.py     # SQLAlchemy async engine & session
│   │   │   └── schemas.py      # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── document_parser.py     # PDF text & table extraction
│   │   │   ├── ocr_processor.py       # Tesseract OCR for scanned docs
│   │   │   ├── financial_extractor.py # Regex + table financial extraction
│   │   │   ├── data_cleaner.py        # Normalise & validate data
│   │   │   ├── news_crawler.py        # SerpAPI + NewsAPI search
│   │   │   ├── litigation_checker.py  # Legal dispute discovery
│   │   │   ├── sector_risk_analyzer.py# Macro sector risk scoring
│   │   │   ├── llm_summarizer.py      # LangChain/OpenAI summaries
│   │   │   ├── risk_scorer.py         # Five Cs evaluation + ML blend
│   │   │   └── cam_generator.py       # Word/PDF report generation
│   │   ├── pipelines/
│   │   │   ├── feature_engineering.py # 20-feature ML input builder
│   │   │   ├── model_training.py      # XGBoost training + synthetic data
│   │   │   ├── prediction_service.py  # Load model & predict risk score
│   │   │   └── explainability.py      # SHAP explanations
│   │   ├── config.py          # Pydantic settings (.env)
│   │   └── main.py            # FastAPI app entry point
│   ├── models/                # Persisted ML models (.pkl)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # React + Vite application
│   ├── src/
│   │   ├── components/
│   │   │   ├── Sidebar.jsx          # Navigation sidebar
│   │   │   ├── ScoreGauge.jsx       # Circular risk score gauge
│   │   │   ├── FiveCsChart.jsx      # Radar chart (Five Cs)
│   │   │   ├── FinancialChart.jsx   # Bar chart (revenue/EBITDA/profit)
│   │   │   ├── LitigationCard.jsx   # Litigation alerts panel
│   │   │   └── NewsSentiment.jsx    # News sentiment feed
│   │   ├── pages/
│   │   │   ├── UploadPage.jsx       # Document upload + company form
│   │   │   ├── RiskDashboard.jsx    # Main dashboard with all metrics
│   │   │   ├── AIInsights.jsx       # Extracted risks & insights
│   │   │   ├── DueDiligence.jsx     # Officer qualitative notes
│   │   │   └── CAMReport.jsx        # Preview & download CAM
│   │   ├── services/
│   │   │   └── api.js               # Axios API client
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css                # Tailwind + custom styles
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── nginx.conf
├── database/
│   └── schema.sql              # Full PostgreSQL schema (8 tables)
├── scripts/
│   ├── train_model.py          # Train XGBoost risk model
│   └── init_db.py              # Create DB tables from schema.sql
├── docker-compose.yml          # DB + Backend + Frontend
├── .env.example
├── .gitignore
└── README.md
```

## Quick Start

### 1. Environment Setup

```bash
# Clone and configure
cp .env.example .env
# Edit .env with your API keys (OPENAI_API_KEY, SERPAPI_KEY, NEWSAPI_KEY)
```

### 2. Run with Docker (Recommended)

```bash
docker-compose up --build
```

This starts:
- **PostgreSQL** on port `5432`
- **Backend API** on port `8000` (Swagger: http://localhost:8000/docs)
- **Frontend** on port `5173` (http://localhost:5173)

### 3. Run Locally (Development)

**Backend:**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Initialize database
python ../scripts/init_db.py

# Train ML model
python ../scripts/train_model.py

# Start server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 4. Train ML Model

```bash
python scripts/train_model.py
```

This generates synthetic training data and saves the XGBoost model to `backend/models/risk_model.pkl`.

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/upload-documents` | Upload company documents (multipart) |
| `POST` | `/api/v1/companies` | Register a new company |
| `GET` | `/api/v1/company-analysis/{id}` | Full analysis for a company |
| `GET` | `/api/v1/risk-score/{id}` | Get latest risk score |
| `POST` | `/api/v1/risk-score` | Compute new risk score |
| `POST` | `/api/v1/research` | Run news + litigation + sector research |
| `POST` | `/api/v1/generate-cam` | Generate Credit Appraisal Memo |
| `GET` | `/api/v1/cam-reports/{id}` | List CAM reports |
| `POST` | `/api/v1/due-diligence-notes` | Add a due diligence note |
| `GET` | `/api/v1/due-diligence-notes/{id}` | List notes for a company |

Full interactive docs: http://localhost:8000/docs

## Modules

### Data Ingestor
- **Document Parser** — PyMuPDF + pdfplumber for text/table extraction
- **OCR Processor** — Tesseract for scanned documents
- **Financial Extractor** — Regex patterns for financial line items
- **Data Cleaner** — Currency normalisation, validation, derived fields, anomaly detection

### Research Agent (Digital Credit Manager)
- **News Crawler** — SerpAPI + NewsAPI aggregation
- **Litigation Checker** — Legal dispute search and classification
- **Sector Risk Analyzer** — Industry-level risk with news sentiment overlay
- **LLM Summarizer** — LangChain/OpenAI for research summaries and executive reports

### Recommendation Engine
- **Risk Scorer** — Five Cs evaluation (Character, Capacity, Capital, Collateral, Conditions)
- **ML Pipeline** — XGBoost regression with 20 engineered features
- **SHAP Explainability** — Feature-level explanations for every prediction
- Produces: Risk score (0–100), grade (AAA–D), recommended amount, rate, and tenure

### CAM Generator
- **Word Generation** — python-docx with professional formatting
- **PDF Conversion** — WeasyPrint / LibreOffice
- Sections: Executive Summary, Company Profile, Financial Analysis, Industry Analysis, Risk Assessment, Recommendation

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React, Vite, Tailwind CSS, Recharts, React Router |
| Backend | Python, FastAPI, SQLAlchemy (async) |
| AI/ML | XGBoost, Scikit-learn, SHAP, LangChain, OpenAI |
| Documents | PyMuPDF, pdfplumber, Tesseract OCR |
| Research | SerpAPI, NewsAPI, BeautifulSoup |
| Database | PostgreSQL |
| Vector Search | FAISS |
| Reports | python-docx, WeasyPrint |
| DevOps | Docker, Docker Compose |

## License

Proprietary — Internal Use Only.
