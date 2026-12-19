# Development Roadmap

## Phase 1: Repository and Contracts

Completed in this scaffold:

- Modular directory structure
- FastAPI route contracts
- Configuration templates
- AI/crawler/catalogue boundaries
- Database migration scaffold
- Widget and dashboard shells
- Test categories and setup checks

## Phase 2: Core Backend

- Completed: normalized Supabase schema, RLS, role authorization, database
  monitoring RPCs, server-only export, bearer-token verification, CORS,
  rate limiting, signed conversation sessions, and lead persistence.
- Pending: live database integration tests and production audit-log retention.

## Phase 3: Knowledge and Product Data

- Completed: robots-aware TShop API-first crawler, HTML fallback, real-data
  extraction, product search/filter/comparison, refresh, change detection,
  stale detection, and Supabase repository.
- ChromaDB-compatible RAG indexing and retrieval are implemented.
- Pending: authorized live Texitech crawler/source indexing and extraction
  integration tests.

## Phase 4: Sales Conversation

- Completed: reusable Ollama inference, model detection, configurable selection,
  retries, timeout, metrics, conversation context, and professional sales prompt.
- Completed: RAG grounding, source restrictions, unavailable-information
  handling, objection handling, and lead qualification.
- Pending: live Ollama and live Supabase end-to-end verification.

## Phase 5: UI and Dashboard

- Completed widget UX/accessibility and existing inquiry-form offer integration.
- Completed role-gated React dashboard views.
- Pending live WordPress embed approval and production domain verification.

## Phase 6: Operations and Production

- Completed: server-side CSV/SQL export, database monitoring, retention,
  backup procedures, deployment guides, security tests, and role controls.
- Pending: approved live infrastructure, hosted AI, Supabase migration apply,
  WordPress embed, production backups, load testing, and CI/CD.

