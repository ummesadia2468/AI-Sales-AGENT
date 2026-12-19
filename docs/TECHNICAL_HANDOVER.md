# Technical Handover

## Repository areas

- `backend/app`: FastAPI API, security, chat, leads, admin, health.
- `ai_services`: Ollama, RAG, sales orchestration.
- `catalogue`: TShop canonical product records and refresh.
- `crawlers`: source-specific crawling boundaries.
- `database/supabase`: migrations, client, monitoring, exports.
- `dashboard`: React Supabase admin application.
- `frontend/widget`: standalone WordPress-compatible widget.

## Deployable artifacts

- Backend container from `backend/Dockerfile`.
- Dashboard static build from `dashboard/Dockerfile`.
- Widget CSS/JS from `frontend/widget`.
- Supabase migrations from `database/supabase/migrations`.

## Required services

Supabase is required for persistence and dashboard authorization. ChromaDB
requires persistent storage. A hosted or dedicated 24/7 inference service is
required for production chat replies. Local Ollama is not a production SLA.

## Approval checkpoints

1. Approved domains and TLS.
2. Supabase project and migration approval.
3. Supabase Auth role assignments.
4. Approved hosted inference service/model.
5. WordPress embed approval.
6. Backup and recovery approval.
7. Privacy/retention approval.
8. Monitoring alert recipients.

## Runbooks

- Health: `/health`.
- Readiness: `/ready`.
- Database health: `/api/v1/admin/database/health`.
- Developer-only usage: `/api/v1/admin/database/usage`.
- Product refresh: `python scripts/crawl_all.py --tshop-url <URL>`.
- Backup: `python scripts/export_backup.py --format all --output backups`.

## Known boundaries

Texitech crawler implementation is not live. Do not represent company content
as indexed until a source record is approved and indexed. TShop prices come
only from the structured repository record and stale records are excluded.
