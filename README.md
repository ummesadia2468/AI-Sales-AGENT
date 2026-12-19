# Texitech Intelligent AI Sales Representative

Enterprise-oriented, modular AI sales automation system for Texitech. The
repository contains a validated Supabase database foundation, FastAPI Ollama
inference integration, source-separated ChromaDB RAG, API contracts, a React
admin dashboard, and a standalone widget. Live Texitech crawling and live
Supabase hosting remain explicitly pending until authorized credentials,
migrations, and infrastructure are supplied.

## Current Status

- Repository initialized with Git.
- FastAPI application and route contracts exist.
- Ollama inference, RAG, sales-engine, crawler, catalogue, Supabase, and auth
  boundaries are separated.
- ChromaDB maintains separate Texitech and TShop collections with text chunks,
  local embeddings, source URLs, freshness metadata, refresh, and deduplication.
- Product prices and availability come only from structured TShop records;
  stale records are marked unavailable rather than sourced from old embeddings.
- TShop catalogue integration prefers WooCommerce API data, falls back to
  public HTML, enforces robots.txt, and records source/retrieval metadata.
- Ollama model detection, configured selection, retries, timeouts, conversation
  context, and response metrics are implemented.
- The sales engine qualifies visitors, interested customers, qualified leads,
  and form-submitted leads; it asks at most one follow-up question and offers
  the existing Texitech inquiry form only for genuine interest.
- Supabase persistence is used for conversation history and consented leads
  when server credentials are configured.
- Genuine-interest responses can embed the existing Texitech Contact Form 7
  inquiry form; a direct form link is used when embedding is disabled or unsupported.
  The original fields, consent, validation, and submission handler remain unchanged.
- The React admin dashboard uses Supabase Auth and real Supabase-backed APIs
  for leads, conversations, customer details, demand, services, crawl status,
  knowledge status, conversion metrics, filtering, pagination, and CSV exports.
- Backend admin APIs enforce CEO read-only and Developer/Admin authorization;
  CEO access cannot use Developer-only database usage endpoints.
- Production deployment, WordPress embedding, onboarding, backup, rollback,
  monitoring, and technical-handover guides are in `docs/`.
- Public widget is implemented and the React dashboard shell is active.
- Supabase Free Plan migrations define normalized tables, foreign keys,
  indexes, timestamps, RLS, role permissions, and monitoring RPCs.
- Server-only database export and health/usage monitoring utilities exist.
- Supabase Auth bearer verification and developer-role authorization exist.
- Unit, integration, security, and end-to-end test categories exist.
- No live website was changed.
- No credentials, product facts, or customer data were invented.

## Architecture

```text
Texitech AI Sales Representative
├── backend/app                 FastAPI application
├── ai_services                 Ollama, RAG, and sales conversation
├── crawlers                    Texitech and TShop crawlers
├── catalogue                   Canonical product catalogue service
├── database/supabase           Server-only database integration and SQL
├── auth                        Authentication and role declarations
├── frontend/widget             Browser-only widget
├── dashboard                   Protected React dashboard
├── tests                       Unit, integration, security, and E2E tests
├── scripts                    Setup, crawl, and backup operations
├── config                     Non-secret TOML defaults
└── docs                        Architecture, setup, security, and roadmap
```

## Major Folders and Files

### Root

- `.env.example`: documented local configuration template. Copy to `.env`;
  never commit `.env`.
- `.gitignore`: excludes secrets, virtual environments, runtime data, logs,
  generated frontend output, and database files.
- `requirements.txt`: Python runtime and development dependencies.
- `pyproject.toml`: Python package discovery, Ruff, MyPy, and Python version
  policy.
- `pytest.ini`: test discovery and test-category markers.
- `Makefile`: setup, checks, tests, lint, type-check, and local run commands.
- `docker-compose.yml`: optional local Ollama and backend composition.
- `backend/Dockerfile`: backend container build.

### FastAPI Backend

- `backend/app/main.py`: creates the FastAPI application and mounts routers.
- `backend/app/api/deps.py`: reusable authorization and settings dependencies.
- `backend/app/api/routes/health.py`: health/readiness contract.
- `backend/app/api/routes/chat.py`: public chat request/response contract.
- `backend/app/api/routes/leads.py`: lead creation contract.
- `backend/app/api/routes/admin.py`: protected administration route shell.
- `backend/app/core/config.py`: environment-backed settings.
- `backend/app/core/logging.py`: structured JSON logging setup.
- `backend/app/core/security.py`: password hashing and JWT helpers.
- `backend/app/schemas/chat.py`: validated chat input/output.
- `backend/app/schemas/lead.py`: validated consent-based lead input.
- `backend/app/services/conversation.py`: conversation engine boundary.
- `backend/app/services/lead.py`: lead persistence boundary.

### AI Services

- `ai_services/ollama/client.py`: Ollama HTTP client and model selection.
- `ai_services/rag/retriever.py`: source-aware RAG retrieval contract.
- `ai_services/sales_engine/engine.py`: sales-conversation orchestration
  boundary.

### Crawlers and Catalogue

- `crawlers/shared/http.py`: shared HTTP policy and fetch helper.
- `crawlers/texitech/crawler.py`: approved Texitech company-page crawl boundary.
- `crawlers/tshop/crawler.py`: API-first TShop crawler with browser fallback.
- `crawlers/tshop/extractor.py`: verified JSON-LD/DOM product extraction.
- `catalogue/models.py`: canonical product facts with source URL and retrieval
  timestamp.
- `catalogue/service.py`: search, category filter, comparison, refresh, change,
  and stale-data operations.
- `catalogue/repository.py`: in-memory and server-only Supabase repositories.

### Supabase and Authentication

- `database/supabase/client.py`: server-only Supabase client factory.
- `database/supabase/migrations/001_supabase_primary.sql`: normalized
  PostgreSQL tables, constraints, indexes, timestamps, and triggers.
- `database/supabase/migrations/002_row_level_security.sql`: developer/admin
  and CEO RLS policies.
- `database/supabase/migrations/003_monitoring.sql`: service-role-only health
  and usage RPCs.
- `database/supabase/export.py`: CSV and SQL data export utility.
- `database/supabase/monitor.py`: database health and usage client.
- `auth/service.py`: Supabase Auth bearer token verification.
- `auth/roles.py`: developer and CEO roles plus permissions.

### Frontend and Dashboard

- `frontend/widget/index.html`: development widget shell.
- `frontend/widget/widget.css`: responsive corporate red-and-white presentation.
- `frontend/widget/widget.js`: browser-only API call; no credentials.
- `dashboard/package.json`: React dashboard dependencies and scripts.
- `dashboard/vite.config.ts`: Vite configuration.
- `dashboard/tsconfig.json`: strict TypeScript configuration.
- `dashboard/src/main.tsx`: React entry point.
- `dashboard/src/App.tsx`: dashboard module shell.
- `dashboard/src/styles.css`: dashboard styling.

### Tests, Scripts, Configuration, and Documentation

- `tests/unit/`: fast configuration and pure behavior tests.
- `tests/integration/`: FastAPI integration tests.
- `tests/security/`: public-secret and authorization contract tests.
- `tests/e2e/`: API contract tests.
- `scripts/setup_check.py`: offline structure and syntax checks.
- `scripts/crawl_all.py`: future crawl orchestration entry point.
- `scripts/export_backup.py`: server-side Supabase CSV/SQL export utility.
- `config/app.toml`: non-secret application defaults.
- `config/rag.toml`: retrieval and chunking defaults.
- `config/crawler.toml`: crawl start URLs and policy defaults.
- `docs/ARCHITECTURE.md`: component and data-flow design.
- `docs/TSHOP_CATALOGUE.md`: TShop access policy, extraction, persistence, and
  real-data testing.
- `docs/DATABASE_SCHEMA.md`: database relationships, RLS, monitoring, and
  export design.
- `docs/SETUP.md`: local setup and deployment prerequisites.
- `docs/SECURITY.md`: security and privacy controls.
- `docs/DATA_SOURCES.md`: source-of-truth and freshness rules.
- `docs/ROADMAP.md`: phase-by-phase implementation plan.

## Setup

Use Python 3.11 or 3.12. Python 3.14 is not part of the declared support range.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
python scripts\setup_check.py
python -m pytest
```

Copy `.env.example` to `.env` and fill only the values required for the
selected phase. Do not add a service-role key to browser configuration.

## Development Rules

1. Implement one phase at a time and run tests after each phase.
2. Preserve existing working behavior.
3. Do not create a duplicate Texitech inquiry form.
4. Inspect the existing form and submission mechanism before integration.
5. Never invent product facts, prices, availability, warranties, delivery terms,
   or company policies.
6. Every product fact must retain source URL and retrieval timestamp.
7. Never expose Supabase service-role credentials in public frontend code.
8. Never promise an order or perform a purchase on a customer's behalf.
9. Keep mock data clearly labeled; real integrations must be separately
   documented.

## Validation

`python scripts/setup_check.py` verifies required files, Python syntax, and that
public frontend files do not contain service-role key markers.

`python -m pytest` runs the current test categories. The tests are intentionally
contract-level until live integrations are implemented.

