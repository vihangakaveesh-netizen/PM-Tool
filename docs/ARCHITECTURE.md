# Architecture & Design Decisions

## System Architecture

```mermaid
flowchart LR
    U[Browser] --> FE[React 19 + TypeScript\nVercel]
    FE -->|HTTPS + Bearer JWT| API[FastAPI + Beanie\nRender Docker]
    API --> EXT[Hybrid Standup Extractor\nLLM / Heuristic Fallback]
    API --> DB[(MongoDB Atlas M0)]
    API -->|/api/metrics| PROM[Prometheus Metrics]
    API -->|/api/reports/export.csv| BI[Power BI / CSV]
```

## Architecture Decision Records (ADRs)

1. **Human-in-the-Loop AI Proposals:** Standup extraction never mutates tasks directly. Every extracted status/progress update is staged in `proposals` for human approval, with an immutable `audit_logs` diff recorded on approval or rejection.
2. **Hybrid LLM + Deterministic Fallback:** When `LLM_API_URL` and `LLM_API_KEY` are configured, extraction uses structured JSON LLM output; otherwise, a zero-cost deterministic scorer (`code` match + assignee boost + `SequenceMatcher`) guarantees offline/CI reliability.
3. **Cross-Origin Bearer + Cookie Auth:** To support Vercel (`*.vercel.app`) calling Render (`*.onrender.com`) without third-party cookie blocking, login returns a JWT stored in `sessionStorage` and sent via `Authorization: Bearer`, while preserving `httpOnly` cookie support for same-origin Docker Compose.
