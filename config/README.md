# Configuration

`app.toml`, `rag.toml`, and `crawler.toml` contain non-secret defaults.

Runtime secrets belong only in `.env`, which is ignored by Git. Public frontend
configuration must be explicitly injected at deployment and must never contain
Supabase service-role credentials.

