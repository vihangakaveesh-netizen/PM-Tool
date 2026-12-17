# PM Tool — AI Standup & Release Tracker

Internal transcript-to-status project manager with **human-in-the-loop AI review**, interactive **Kanban board**, **Planned vs. Actual** analytics, and an **ITSM Change Audit Log**.

## Architecture

```
React 19 + TypeScript (Vercel)
        │  HTTPS + Bearer JWT
        ▼
FastAPI + Beanie (Render Free Docker) ──► Hybrid AI Extractor (LLM or Heuristic)
        │
        ▼
MongoDB Atlas (Free M0)
```

## Key Features

- **AI Standup Extractor (`backend/app/agents/extractor.py`):** Parses `Speaker: update` meeting transcripts, matches utterances to tasks via code/title/assignee scoring, detects status & blockers, and supports optional external LLM endpoints with deterministic heuristic fallback.
- **Human-in-the-Loop Proposal Queue:** Every extracted status/progress update requires human review (with editable status & progress overrides) before modifying board state.
- **Interactive Kanban Board:** 4-column drag-and-drop board (`@dnd-kit/core`) with priority badges, blocker alerts, and progress tracking.
- **Planned vs. Actual Analytics:** Real-time KPIs and Recharts bar charts comparing planned vs. actual task progress.
- **ITSM Change Audit Log:** Immutable before/after state diff trail for every task update and AI proposal decision.
- **Evaluation Benchmark (`backend/tests/test_extractor.py`):** Automated unit tests + F1 benchmark for standup extraction.

## Quick Start (Docker Compose)

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173` (default login: `admin@pm-tool.local` / `changeme`)
- Backend API & Swagger Docs: `http://localhost:8000/docs`

## Free Cloud Deployment (Vercel + Render + MongoDB Atlas)

1. **MongoDB Atlas (Free M0):** Create a cluster and copy your connection string (`MONGODB_URI`).
2. **Render (Free Docker Web Service):** Deploy from this repo using `render.yaml` (`./backend/Dockerfile`, health check `/api/health`). Set `MONGODB_URI` and `CORS_ORIGINS` (your Vercel URL).
3. **Vercel (Hobby Free):** Import `frontend/` as a Vite project and set `VITE_API_URL` to your Render service URL.
