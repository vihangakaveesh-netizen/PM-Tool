# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `main` branch / current production deployment | Yes |
| Older commits, tags and forks | No |

This is a portfolio project maintained by one person. Fixes land on `main` only.

## Secret Management

- All secrets are read from environment variables (`backend/app/config.py`). Placeholders live in `.env.example`; real `.env` files are git-ignored and must never be committed.
- Production secrets are set in the Render and Vercel dashboards: `MONGODB_URI`, `JWT_SECRET`, `FIRST_ADMIN_PASSWORD`, `WEBHOOK_SECRET`, `LLM_API_KEY`.
- `VITE_*` values are bundled into the public frontend and must never hold secrets. `VITE_DEMO_PASSWORD` is a demo-only credential.
- Change `FIRST_ADMIN_PASSWORD` and the seeded member password (`changeme`) in any shared deployment.
- Every push is scanned with Gitleaks in CI (`.github/workflows/ci.yml`). If a secret is exposed, rotate it first, then remove it from history.

## Security Controls in Place

- Bcrypt password hashing; JWT via `Authorization: Bearer` or an HttpOnly cookie.
- Login rate limiting (15 requests/min per client) in `backend/app/middleware.py`.
- Webhook shared secret compared in constant time (`hmac.compare_digest`).
- Pydantic validation on every request body; CORS restricted to `CORS_ORIGINS`.
- AI proposals never change task state without human approval, and every change is written to the audit log.

## Reporting a Vulnerability

Please **do not open a public issue**. Report privately by either:

- GitHub: **Security → Report a vulnerability** on this repository (private vulnerability reporting), or
- Email: [vihangapalliyage@gmail.com](mailto:vihangapalliyage@gmail.com) with the subject `SECURITY: pm-tool`.

Include the affected endpoint or file, reproduction steps and the impact you observed. You can expect an acknowledgement within 3 business days and a status update within 14 days (best effort). Please give a reasonable window to fix the issue before public disclosure. Testing must stay within your own local deployment or the public demo accounts; do not run denial-of-service or data-destructive tests against the live demo.
