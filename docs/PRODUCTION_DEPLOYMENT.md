# Authorized Production Deployment Guide

## Approval gate

No cloud resources, DNS records, subscriptions, WordPress changes, or live
form submissions may occur until Texitech authorizes and approves a deployment.
The approved domain owners must supply DNS and TLS ownership.

## Architecture

- Frontend dashboard: static React build on an approved HTTPS host.
- Widget assets: static `frontend/widget/widget.js` and `widget.css` on an
  approved CDN/static host, or approved WordPress static-file location.
- Backend: containerized FastAPI/Uvicorn service behind HTTPS reverse proxy.
- Database: Supabase project in an approved region with RLS enabled.
- AI: hosted inference endpoint or managed GPU service, not a local Ollama
  process on a developer workstation.
- Crawl worker: scheduled container or cron invoking `scripts/crawl_all.py`.
- Monitoring: HTTPS uptime checks, application logs, database health, and
  alerting.

## Domains

Use explicit approved origins, for example:

```text
Backend:    https://api.admin.example
Dashboard:   https://admin.example
Widget CDN:  https://cdn.example/widget/
Staging:     https://staging-api.example
Live form:   https://www.texitech.com/ai-sale-agent/
```

Set `ALLOWED_ORIGINS` only to the exact dashboard origin. Do not use `*`.

## Backend

1. Build and scan `backend/Dockerfile`.
2. Run as the unprivileged `appuser`.
3. Inject `.env.production.example` values through the platform secret store.
4. Use HTTPS termination at the reverse proxy/load balancer.
5. Restrict container ports to loopback or private networking.
6. Configure `/health` and `/ready` probes.
7. Apply migrations in a staging database before production.

## Frontend

1. Build with `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and
   `VITE_API_URL` as build arguments.
2. Deploy `dashboard/dist` to static hosting.
3. Configure SPA fallback to `index.html`.
4. Add HTTPS, cache policy, CSP, and security headers.
5. Never place `SUPABASE_SERVICE_ROLE_KEY`, Supabase JWT secret, webhook secret,
   or chat-session secret in Vite variables.

## AI hosting

Local Ollama is development-only. Production options:

- Managed hosted LLM API behind a server-only credential.
- Azure AI Foundry/container deployment with autoscaling and private endpoints.
- Dedicated GPU VM or Kubernetes service with persistent model storage.
- Ollama container on a managed host only with a persistent volume, pinned
  model image, health checks, autoscaling policy, and 24/7 monitoring.

The backend must not expose inference provider credentials to the browser.

## Monitoring and logging

- Scrape or push application JSON logs to an approved log platform.
- Alert on 5xx rate, `/ready` failures, database health, crawl failures,
  Ollama latency/unavailability, and disk/memory pressure.
- Redact message content, customer details, authorization headers, cookies,
  secrets, and source payloads.
- Store the request ID and route name but not PII.
- Retain logs according to the approved privacy and security policy.

## Scheduled crawling

Run `scripts/crawl_all.py --tshop-url ...` on an approved schedule. Use a
secretless job identity and approved URLs only. Texitech crawling remains
disabled until that crawler is authorized and implemented.

Recommended starting schedule:

- TShop catalogue refresh: daily.
- Stale verification: on demand and before answering product price questions.
- Supabase backup export: daily.
- Retention purge: monthly, after legal/privacy approval.

## Backup and recovery

1. Enable Supabase PITR or paid scheduled backups where available.
2. Run server-only CSV/SQL exports.
3. Encrypt and restrict backup storage.
4. Restore into staging monthly.
5. Verify migration state, row counts, RLS, role assignments, and key queries.
6. Document recovery point objective and recovery time objective.

## Rollback

1. Stop traffic or route DNS/load balancer to the previous frontend/backend.
2. Re-deploy the previous immutable container image and frontend build digest.
3. Restore configuration and environment variables from the secret store.
4. Do not roll back database migrations without a tested down migration.
5. If migrations require it, restore a pre-change backup in a staging project
   before replaying production traffic.
6. Record incident timestamps and verify `/health`, `/ready`, auth, chat, and
   a read-only admin view.

## Free versus paid services

| Service | Typical free option | Paid/operational cost trigger |
|---|---|---|
| Supabase database | Free project tier may cover limited database, bandwidth, backup, and Auth usage | Paid tier for PITR, higher limits, production SLA, or backup retention |
| React dashboard hosting | Static hosting may have a free tier | Paid tier for custom domain, team controls, traffic, or SLA |
| Backend hosting | Local/staging free VM may exist | Paid compute, TLS, uptime, autoscaling, private networking, or managed container hosting |
| ChromaDB | Local persistent disk within backend hosting | Paid managed storage or a managed vector service at scale |
| Local Ollama | Free software and local hardware | Not suitable for 24/7 public inference; GPU, hosting, or model API is paid |
| Managed AI inference | Some providers offer limited free credits | Usage fees, GPU capacity, or committed hosting for 24/7 production |
| WordPress form | Existing Texitech hosting remains subject to its current plan | No replacement form should be purchased or added |
| Monitoring/logging | Basic hosting health checks or local logs may be free | Paid retention, alerting, tracing, and incident tooling |
| Backups | Supabase/app export scripts may avoid an immediate paid backup feature | Paid PITR/object storage and restore testing often carry cost |
