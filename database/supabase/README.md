# Supabase Database

This directory contains server-side Supabase integration and SQL migrations.

- `client.py` creates a backend-only client using the service-role key.
- `export.py` creates CSV and SQL data exports.
- `monitor.py` calls service-role-only database health and usage RPCs.
- `migrations/` contains ordered PostgreSQL schema migrations.
- Never copy the service-role key into widget or dashboard code.

Apply migrations in order:

1. `001_supabase_primary.sql`
2. `002_row_level_security.sql`
3. `003_monitoring.sql`
4. `004_tshop_price_history.sql`

Run `python scripts/setup_check.py` before applying migrations.


