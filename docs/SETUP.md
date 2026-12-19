# Setup

## Local Requirements

- Python 3.11 or 3.12
- Node.js 20 or newer for the React dashboard
- Ollama with a locally installed Qwen model
- Optional Docker for local Ollama/container orchestration
- Supabase project only when database integration is enabled

## Backend

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
python scripts\setup_check.py
python -m pytest
python -m uvicorn backend.app.main:app --reload
```

## Ollama

```powershell
ollama list
ollama run <model-name-from-ollama-list>
```

The model is configured through `OLLAMA_MODEL`. Set it to `auto` to detect
installed local models and prefer a non-coder Qwen model. Set it to an exact
installed name to force that model. The repository does not assume a model
name. No credential is hardcoded in frontend code.

## TShop Browser Fallback

Install the optional Chromium runtime only when browser fallback is needed:

```powershell
python -m pip install 'playwright>=1.49,<2'
python -m playwright install chromium
```

The crawler remains HTTP-first and uses the WooCommerce Store API when
available. Browser fallback does not bypass Cloudflare challenges.

## Dashboard

```powershell
cd dashboard
npm install
npm run dev
```

## Supabase

Create a Supabase project only after explicit approval. Apply migrations only
after review. Keep `SUPABASE_SERVICE_ROLE_KEY` in backend `.env`, never in
browser code or Git.

Apply the ordered migrations in `database/supabase/migrations` through the
Supabase SQL editor or a PostgreSQL migration runner. After applying the
migrations, assign the first developer role as documented in
`docs/DATABASE_SCHEMA.md`.

Validate migration syntax before applying:

```powershell
python -m sqlfluff parse database\supabase\migrations\001_supabase_primary.sql --dialect postgres
python -m sqlfluff parse database\supabase\migrations\002_row_level_security.sql --dialect postgres
python -m sqlfluff parse database\supabase\migrations\003_monitoring.sql --dialect postgres
python -m sqlfluff parse database\supabase\migrations\004_tshop_price_history.sql --dialect postgres
```

