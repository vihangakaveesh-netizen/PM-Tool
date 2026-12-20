## Change Request Summary

<!-- One or two sentences: what changes and who is affected. Link the ticket / issue. -->

**Ticket / Issue:** 

## Change Type

- [ ] **CR** (Change Request: planned change to existing behaviour or configuration)
- [ ] **Feature** (new capability)
- [ ] **Bugfix** (defect correction)
- [ ] **KTLO** (keep-the-lights-on: dependency bumps, maintenance, docs, CI)

**Risk:** [ ] Low  [ ] Medium  [ ] High

## Root Cause / Motivation

<!-- Bugfix: what failed, why, and how this change prevents it. CR / Feature: the business or operational reason. -->

## Impact Assessment

- [ ] API contract change (endpoints under `/api/*`, request/response shapes)
- [ ] MongoDB document shape change (Beanie models in `backend/app/models/`)
- [ ] AI extractor behaviour change (`backend/app/agents/extractor.py`) — F1 benchmark re-run below
- [ ] New or changed environment variables (documented in `.env.example` / `render.yaml`)
- [ ] Frontend only

## Automated Validation Checklist

- [ ] **Unit tests:** `cd backend && python -m unittest discover -s tests -v` passes (extractor F1, observability, webhook)
- [ ] **Frontend build:** `cd frontend && npm run build` passes
- [ ] **E2E:** `cd frontend && npx playwright test` passes against a backend with `SEED_DEMO_DATA=true`
- [ ] **Postman / API validation:** `npx newman run postman/pm-tool.postman_collection.json --env-var "baseUrl=http://localhost:8000"` passes
- [ ] **Security / secrets:** Gitleaks CI job green; no `.env`, tokens or real credentials committed; `WEBHOOK_SECRET` / `JWT_SECRET` not logged
- [ ] **Observability:** `GET /api/health` returns `200 {"status":"ok"}` and `GET /api/metrics` returns Prometheus text after deploy
- [ ] **Terraform (if `infra/terraform/` changed):** `terraform fmt -check && terraform validate`

## Evidence

<!-- Screenshots, Newman summary, or log excerpts. -->

## Rollback Plan

<!-- Fill in the exact steps for this change. Defaults: -->

1. **Backend (Render):** redeploy the previous successful deploy from the Render dashboard (Deploys → Rollback), or `git revert <sha>` and push.
2. **Frontend (Vercel):** promote the previous production deployment (Instant Rollback).
3. **Data:** MongoDB has no migrations. If this change rewrites documents, describe the reverse script or Atlas snapshot to restore: 
4. **Verify after rollback:** `/api/health` 200, demo login works, Newman suite green.

## Post-Deployment Verification

- [ ] `/api/health` and `/api/version` (`git_sha` matches this merge) checked on the live API
- [ ] 1-Click Demo Admin Login works on the live frontend
- [ ] portfolio-hub status badge shows `UP`
