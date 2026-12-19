# Backend Cloud Deployment

The FastAPI backend is container-ready. It does not require paid deployment
features for initial hosting.

## Recommended Low-Cost Architecture

- Supabase Free Plan: PostgreSQL and Supabase Auth.
- Azure Container Apps consumption: backend container.
- Azure Static Web Apps Free: React dashboard.
- Azure Container Apps or a host-provided HTTPS ingress: public widget API.

The widget and dashboard may instead use Render Web Service and Render Static
Site. Confirm current free-tier limits before selecting a provider.

## Required Runtime Environment

Set these in the hosting platform's secret/environment configuration:

```text
APP_ENV=production
ALLOWED_ORIGINS=https://www.texitech.com,https://approved-dashboard.example

SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=<public-anon-key>
SUPABASE_SERVICE_ROLE_KEY=<backend-only-secret>
SUPABASE_JWT_SECRET=<Supabase-JWT-secret>

AI_PRIMARY_PROVIDER=gemini
GEMINI_API_KEY=<Google-AI-secret>
GEMINI_MODEL=gemini-3-flash-preview
GEMINI_BASE_URL=https://generativelanguage.googleapis.com
GEMINI_TIMEOUT_SECONDS=60

JWT_SECRET_KEY=<random-secret-at-least-32-characters>
CHAT_SESSION_SECRET=<different-random-secret-at-least-32-characters>
CHROMA_PERSIST_DIRECTORY=/var/lib/texitech/chroma

TEXITECH_INQUIRY_FORM_URL=https://www.texitech.com/ai-sale-agent/
TEXITECH_INQUIRY_FORM_EMBED_SUPPORTED=true
TEXITECH_INQUIRY_WEBHOOK_SECRET=<optional-authorized-webhook-secret>
```

Never expose `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`,
`SUPABASE_DB_PASSWORD`, `GEMINI_API_KEY`, `JWT_SECRET_KEY`,
`CHAT_SESSION_SECRET`, or Supabase personal access tokens in Vite variables,
browser code, Docker build arguments, logs, or public environment examples.

## Container

Build from the repository root:

```powershell
docker build -f backend/Dockerfile -t texitech-sales-api .
docker run --env-file .env.production -p 8000:8000 texitech-sales-api
```

The Dockerfile runs the process as a non-root user and exposes port 8000.

For the local compose file:

```powershell
docker compose -f docker-compose.prod.yml up -d
```

Production containers must use HTTPS termination through the hosting platform
and must not expose port 8000 publicly without the platform ingress.

## RAG Storage

ChromaDB uses `/var/lib/texitech/chroma` in production. Attach persistent
storage or an external database-backed vector store. A container restart or
redeployment may erase an ephemeral RAG index. Run Texitech ingestion after
provisioning persistent storage or migrate RAG storage to the database before
production scale-out.

```powershell
python scripts/ingest_texitech_knowledge.py --max-pages 30
```

Live TShop refresh requires an authorized TShop URL and working source access.
Cloudflare protection may remain a live-data blocker.

## Health and HTTPS

- Liveness: `GET /health`
- Readiness: `GET /ready`
- Readiness verifies Supabase and the configured Gemini provider.
- Configure HTTPS and HSTS at the hosting ingress.
- Set `ALLOWED_ORIGINS` to the exact Texitech and dashboard origins.

## Secret Handling

Store values in the cloud platform's secret manager or environment settings.
Do not commit `.env`, `.env.production`, or service-role credentials.

The currently exposed Supabase Personal Access Token must be revoked and
replaced before production use. Supabase Personal Access Tokens are not runtime
database secrets and must never be placed in deployment environment files.
