# PM Tool: AI Standup & Release Tracker

**Turns meeting transcripts into task status proposals that a human must approve, with every change recorded in an ITSM-style audit log.**

![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.12-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas_M0-47A248?logo=mongodb&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Vite-3178C6?logo=typescript&logoColor=white)
![Playwright](https://img.shields.io/badge/E2E-Playwright-2EAD33?logo=playwright&logoColor=white)
![Terraform](https://img.shields.io/badge/IaC-Terraform_AWS-7B42BC?logo=terraform&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

> **Live Demo:** Deploying Soon (Vercel + Render + MongoDB Atlas). The free Render API may take about 30 seconds to wake up on the first request; the login page shows a "Waking up" notice while it does.

## 1-Click Demo Credentials

The login page has a **1-Click Demo Admin Login** button. With `SEED_DEMO_DATA=true` (the default), the backend seeds a "Telco Release Automation - Q1" project with sample tasks on first start.

| Role | Email | Password | Source |
|---|---|---|---|
| Admin | `admin@pm-tool.local` | `changeme` | `FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD` |
| Member | `member@pm-tool.local` | `changeme` | `backend/app/seed.py` |

Change both passwords in any shared deployment.

**15-second tour:** Demo login → **Board** (drag a card between columns) → **Transcripts** (paste `Speaker: update` lines and extract) → approve or edit a proposal → **Audit** (see the before/after diff).

## Architecture

```mermaid
flowchart LR
    UI["React 19 + TypeScript SPA<br/>Vercel<br/>@dnd-kit Kanban, Recharts"]
    API["FastAPI + Beanie<br/>Render Docker<br/>JWT, rate limit, JSON logs"]
    EXT["Hybrid extractor<br/>agents/extractor.py"]
    LLM["Optional LLM endpoint<br/>LLM_API_URL"]
    DB[("MongoDB Atlas M0<br/>users, projects, tasks,<br/>proposals, audit logs")]
    WH["External webhook<br/>POST /api/transcripts/webhook"]
    subgraph AWS["Reference IaC (infra/terraform, not applied)"]
        ALB["ALB"] --> ECS["ECS Fargate"]
    end
    UI -->|"HTTPS + Bearer JWT (VITE_API_URL)"| API
    WH -->|X-Webhook-Secret| API
    API --> EXT
    EXT -.->|if configured| LLM
    EXT -->|"no LLM: deterministic scoring"| HEU["Heuristic matcher"]
    API -->|Motor| DB
```

## Key Engineering Decisions & Trade-offs

- **Human-in-the-loop by design.** The extractor never writes to the board. It creates proposals that a person approves, edits (status and progress overrides) or rejects. This is slower than auto-applying updates, but it matches change-management practice and prevents a bad extraction from silently corrupting status.
- **Hybrid LLM + deterministic extractor.** If `LLM_API_URL` is set, an external model is used; otherwise a heuristic matcher scores utterances against task code, title and assignee. The demo works with no API key and the heuristic path is unit-tested with an F1 benchmark (`backend/tests/test_extractor.py`).
- **Immutable audit trail.** Every task change and proposal decision stores a before/after diff. Writes cost slightly more, but "who changed what and when" is always answerable.
- **MongoDB with Beanie.** Proposals and audit diffs are document-shaped and the free Atlas tier keeps hosting at $0. There are no multi-document transactions in the approval flow.
- **AWS Terraform as a reference, not the live target.** `infra/terraform/` describes VPC, ALB, ECS Fargate, ECR, Secrets Manager and CloudWatch for the same container. The live demo stays on free tiers.

## Local Quick Start

```bash
docker compose up --build
# Frontend:  http://localhost:5173  (use the 1-Click Demo Admin Login)
# API docs:  http://localhost:8000/docs
```

## API & Observability Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness probe (Render health check, portfolio-hub status) |
| `GET /api/version` | App name, version, `GIT_SHA` |
| `GET /api/metrics` | Prometheus text: request count, average latency, requests by status |
| `GET /docs` | Swagger UI (FastAPI OpenAPI) |
| `POST /api/transcripts/webhook` | Ingest transcripts from external tools (`X-Webhook-Secret` header) |

## Tests

```bash
cd backend && python -m unittest discover -s tests      # extractor, observability, webhook
cd frontend && npm run build
cd frontend && npx playwright test                       # needs the backend running with SEED_DEMO_DATA=true
```

CI (`.github/workflows/ci.yml`) runs Gitleaks secret scanning, Ruff + backend unit tests, the frontend build, and Docker builds for both images.

## Free Cloud Deployment

1. **MongoDB Atlas (M0):** create a cluster and copy `MONGODB_URI`.
2. **Render (free Docker):** deploy with `render.yaml` (`./backend/Dockerfile`, health check `/api/health`). Set `MONGODB_URI` and `CORS_ORIGINS` (your Vercel URL).
3. **Vercel:** import `frontend/` as a Vite project and set `VITE_API_URL` to the Render URL.
