# SahiDaam AI

> **सही दाम, सही हिसाब, सही जानकारी।**  
> An independent AI-powered bill understanding and price verification platform for Indian consumers — launching with Gold & Silver in Hindi, English, and regional languages.

## What's Included in This Working MVP

- **Flask REST API (`backend/`)**
  - SQLAlchemy models matching the finalized database blueprint (SQLite out-of-the-box; switch to PostgreSQL via `DATABASE_URL`)
  - Deterministic Python `Decimal` calculation engine (`app/services/calculation_service.py`)
  - Market benchmark price engine (`app/services/price_service.py`) with IBJA December 2026 seeded snapshot (explicitly marked `is_live: false`, excl. GST & making charges) and purity-adjusted Silver 925 comparison
  - Hybrid OCR/extraction service (`app/services/ocr_service.py`): uses Gemini Vision if `GEMINI_API_KEY` is configured, reads embedded PDF text hints, includes 4 illustrative sample bills, and falls back honestly to an editable review form
  - Grounded multilingual AI explanation & Q&A service (`app/services/ai_service.py`) supporting **Hindi, English, Bhojpuri, Marathi, and Tamil**
  - JWT + Mobile OTP authentication (plus instant Demo session)
  - 11 automated `pytest` tests (`backend/tests/`)
- **Vue 3 Web App (`web/`)**
  - Rural-first, accessible warm UI with **Hindi/English/regional switcher** and **A+ Large Text Mode**
  - Mobile sticky bottom nav + responsive desktop navigation
  - Home dashboard, Camera/PDF bill scanner, side-by-side editable Extraction Review, Bill Analysis Report (with **Audio Read-Aloud** & embedded **Voice Q&A**), Market Rates with 7-day SVG trend chart & calculator, Bill History, Ask AI, and Profile/Admin source monitor
- **AI Assets & Specs (`ai/`, `docs/`)**
  - Grounded system prompt (`ai/prompts/system_prompt.txt`), extraction JSON schema (`ai/schemas/bill_extraction.json`), evaluation cases (`ai/evaluation/test_cases.json`)
  - `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/API_SPEC.md`, `docs/DATABASE_SCHEMA.md`
  - `docker-compose.yml` for PostgreSQL + Redis when moving beyond local SQLite

## Quick Start

### 1. Backend (Flask API — port `5001`)
```bash
cd backend
uv venv --python python3 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python run.py
```

Run tests:
```bash
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
```

### 2. Frontend (Vue 3 + Vite — port `5173`)
```bash
cd web
npm install
npm run dev
```

Open `http://localhost:5173` (Vite proxies `/api` to `http://127.0.0.1:5001`).

## Optional Live Providers (`.env`)
Copy `.env.example` to `.env` to enable:
- `GEMINI_API_KEY` — enables automatic Vision OCR extraction and Gemini-powered explanations/Q&A (strictly grounded in backend `Decimal` calculations).
- `DATABASE_URL` — switch from SQLite to PostgreSQL (`docker compose up -d db redis`).
- `LIVE_PRICE_API_URL` / `LIVE_PRICE_API_KEY` — connect a licensed live bullion rate feed.

## Important Transparency Notes
- **Arithmetic vs. Purity:** Verifying a bill's arithmetic is strictly separate from verifying physical metal purity. Physical authenticity can only be confirmed via BIS Hallmark / HUID.
- **No Unfair Accusations:** A difference between billed rate and benchmark reference is never automatically labeled fraud.
- **Freshness Honesty:** Seeded IBJA December 2026 rates are clearly marked as a cached benchmark snapshot (excluding 3% GST & making charges) until a licensed live feed is connected.
