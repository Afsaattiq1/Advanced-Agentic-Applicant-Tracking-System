<<<<<<< HEAD
# Advanced Agentic Applicant Tracking System (ATS)

> **Core Principle:** Retrieve broadly. Rank carefully. Explain with evidence. Keep consequential decisions with an authenticated human.
> A candidate ranking is a recommendation, not a verdict. Every claim must be traceable. Every model must be visible. Every consequential decision must remain human-approved.

## Architecture Overview
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS ("Indigo Intelligence" light/dark theme) + Framer Motion + TanStack Query + Zustand + Recharts + Lucide icons.
- **Backend:** Python + FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic + PostgreSQL 16 + `pgvector` (with SQLite local fallback for offline development).
- **AI Engine:** PyMuPDF / python-docx / Tesseract OCR fallback, section & provenance extractor, ESCO/custom skill normalizer (`data/skills/skills_taxonomy.json`), Okapi BM25, `bge-m3` dense retrieval, Reciprocal Rank Fusion (RRF), bounded `bge-reranker-v2-m3` cross-encoder reranking, and evidence-gated score decomposition.
- **Agents & State Machine:** 6 specialized agents (`PlannerAgent`, `JobAnalyzerAgent`, `ResumeExtractorAgent`, `RetrievalAgent`, `RankingAgent`, `CriticComplianceAgent`) coordinated by an explicit typed state machine (`agents/graph.py`, `agents/state.py`) with persisted checkpoints, bounded retries (`max=2`), allowlisted tools (`agents/tools.py`), and sanitized traces.

## Quick Start (Local Offline Mode)

### 1. Backend
```bash
python -m pip install -r backend/requirements.txt
python scripts/seed.py
python scripts/run_eval.py
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Docker Compose (PostgreSQL 16 + pgvector + API + Frontend)
```bash
cp .env.example .env
docker compose up --build
```

## Demo Accounts (Synthetic Seeded Data)
Password for all demo accounts: `Password123!`
- Recruiter: `recruiter@ats.example`
- Approver: `approver@ats.example`
- Admin: `admin@ats.example`
- Evaluator: `evaluator@ats.example`
- Operator: `operator@ats.example`

## Running Tests & Scripts
```bash
python -m pytest backend/tests -v
cd frontend && npm test && npm run build
python scripts/gen_openapi.py
python scripts/reset.py
```
=======
# Advanced-Agentic-Applicant-Tracking-System
Indigo ATS is an offline-capable, agentic Applicant Tracking System built with React, FastAPI, and a 6-agent state machine. It combines hybrid retrieval (BM25, BGE-M3, RRF) and bounded cross-encoder reranking with decomposed scoring, page-level resume evidence, RBAC security, and human-only hiring approvals.
>>>>>>> 82249393a3f1e0ccfddd00981445d55ff3596325
