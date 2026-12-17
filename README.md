# PM Tool

Internal transcript-to-status project manager. Status proposals come from meeting transcripts, and a person confirms each one before anything is written.

> **Status: early skeleton.** Authentication and user management work. The project, task, transcript, proposal and report endpoints are placeholders that return empty lists. The AI extraction step is not wired in yet.

## What works today

- Login and logout with JWT, sent as an httpOnly cookie or an `Authorization: Bearer` header
- Role-based access (admin and regular users)
- Admin user management: list, create and update users
- First admin user created on startup from environment variables
- React app with a login page, a protected app shell and an admin-only Users page
- Health check at `GET /api/health`

## Planned

See [`docs/ORIGINAL_SPEC.md`](docs/ORIGINAL_SPEC.md) for the full feature spec, data model and AI prompts. Highlights:

- Task board and list views with status, priority and progress history
- AI standup assistant that reads a meeting transcript, matches speakers and tasks (fuzzy matching), and proposes progress updates for human review
- Planned vs. actual progress charts

The spec describes an earlier design with Flask, FastAPI and Groq. This repo uses a single FastAPI backend with MongoDB instead. `backend/app/agents/` is reserved for the extraction agents.

## Stack

- Frontend: Vite, React 19, TypeScript, TanStack Query, React Router
- Backend: FastAPI, Beanie and Motor, MongoDB
- Auth: JWT with bcrypt password hashing

## Quick start

Prerequisites: Python 3.11 or later, Node.js 18 or later, and Docker (or a local MongoDB).

1. Start MongoDB.

   ```bash
   docker compose up -d
   ```

2. Backend (<http://localhost:8000>, interactive docs at `/docs`).

   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   copy .env.example .env        # macOS/Linux: cp .env.example .env
   uvicorn app.main:app --reload --port 8000
   ```

3. Frontend (<http://localhost:5173>).

   ```bash
   cd frontend
   cp .env.example .env          # set VITE_API_URL if the API is not on the default URL
   npm install
   npm run dev
   ```

Default admin from `backend/.env.example`: `admin@pm-tool.local` / `changeme`. Change `FIRST_ADMIN_PASSWORD` and `JWT_SECRET` in your `.env` before using this anywhere real.

## Configuration (`backend/.env`)

| Name | Default | Purpose |
|---|---|---|
| `APP_NAME` | `pm-tool` | FastAPI title |
| `MONGODB_URI` | `mongodb://127.0.0.1:27017` | MongoDB connection |
| `MONGODB_DB` | `pm_tool` | Database name |
| `JWT_SECRET` | placeholder | Token signing secret. Use a long random value. |
| `JWT_EXPIRE_MINUTES` | `10080` | Token lifetime (7 days) |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed browser origins |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |
| `FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD` / `FIRST_ADMIN_NAME` | see `.env.example` | Admin created on first start |

## API

| Prefix | Status |
|---|---|
| `/api/auth` (`POST /login`, `POST /logout`, `GET /me`) | Implemented |
| `/api/users` (`GET`, `POST`, `PATCH /{id}`) | Implemented |
| `/api/projects`, `/api/tasks`, `/api/transcripts`, `/api/proposals`, `/api/reports` | Placeholder |
| `GET /api/health` | Implemented |

## Layout

```
backend/app/    FastAPI app (routers, models, schemas, security, seed)
frontend/src/   React app (auth, pages, API client)
docs/           Original product spec
docker-compose.yml   MongoDB for local development
```
