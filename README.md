# OSINT FYP — AI-Integrated OSINT Based Social Media & Cyber Footprint Analysis System
**Student:** SriRaam A/L Chandran | **ID:** TP077811

---

## Project Structure
```
osint-fyp/
├── backend/
│   ├── app/
│   │   ├── models/        # 10 database tables (SQLAlchemy)
│   │   ├── routes/        # 5 API blueprint modules
│   │   ├── services/      # OSINT + AI logic (Phase 2-5)
│   │   └── utils/         # helpers (hashing, etc.)
│   ├── config.py          # all config + API keys
│   └── run.py             # entry point
├── frontend/              # React app (Phase 7)
├── reports/               # generated PDF reports
├── evidence/              # saved evidence files
├── .env.example           # copy to .env and fill in keys
└── requirements.txt       # all Python packages
```

---

## Setup Instructions

### 1. Create and activate virtual environment
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
```

### 2. Install Python packages
```bash
pip install -r requirements.txt
```

### 3. Download spaCy language model
```bash
python -m spacy download en_core_web_sm
```

### 4. Create the database
Open pgAdmin or psql and run:
```sql
CREATE DATABASE osint_fyp;
```

### 5. Set up environment variables
```bash
copy .env.example .env
# Then open .env and fill in your API keys and DB password
```

### 6. Run the backend
```bash
cd backend
python run.py
```
Backend runs at: http://localhost:5000
Health check: http://localhost:5000/api/health

---

## API Endpoints
| Method | Route | Purpose |
|--------|-------|---------|
| GET | /api/health | Health check |
| GET/POST | /api/cases/ | List / create cases |
| GET | /api/cases/<id> | Case details |
| GET | /api/cases/<id>/audit | Chain of custody log |
| POST | /api/collect/reddit | Collect Reddit data |
| POST | /api/collect/twitter | Collect Twitter data |
| POST | /api/collect/youtube | Collect YouTube data |
| POST | /api/osint/email | Email lookup |
| POST | /api/osint/domain | Domain/WHOIS lookup |
| POST | /api/osint/ip | IP address lookup |
| POST | /api/osint/phone | Phone number lookup |
| POST | /api/osint/threat | VirusTotal threat check |
| POST | /api/analyse/<id> | Run AI analysis |
| GET | /api/analyse/graph/<id> | Entity correlation graph |
| POST | /api/reports/<id> | Generate PDF report |

---

## Objectives Mapping
| Objective | Modules |
|-----------|---------|
| 1 — OSINT research | Documented in Part 1 report |
| 2 — Social media acquisition + metadata | services/reddit.py, services/twitter.py, services/youtube.py, services/metadata.py |
| 3 — Cyber footprint + forensic report | services/osint_lookup.py, services/report_generator.py |
| 4 — AI assisted analysis | services/sentiment.py, services/ner.py, services/anomaly.py, services/graph.py |
