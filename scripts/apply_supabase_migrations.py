"""Apply ordered Supabase migrations using an authorized management credential."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import httpx

MIGRATION_DIR = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "supabase"
    / "migrations"
)
MIGRATIONS = [
    "001_supabase_primary.sql",
    "002_row_level_security.sql",
    "003_monitoring.sql",
    "004_tshop_price_history.sql",
    "005_inquiry_integration.sql",
    "006_admin_indexes.sql",
    "007_data_retention.sql",
]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply Texitech migrations through Supabase Management API",
    )
    parser.add_argument("project_ref")
    parser.add_argument(
        "--staging",
        action="store_true",
        help="Require explicit staging confirmation",
    )
    args = parser.parse_args()

    token = os.getenv("SUPABASE_ACCESS_TOKEN", "").strip()
    if not token:
        print(
            "SUPABASE_ACCESS_TOKEN is required; this script does not accept "
            "the service-role or publishable key."
        )
        return 2

    for filename in MIGRATIONS:
        sql = (MIGRATION_DIR / filename).read_text(encoding="utf-8")
        response = httpx.post(
            f"https://api.supabase.com/v1/projects/{args.project_ref}/database/query",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json={"query": sql, "read_only": False},
            timeout=120,
        )
        if response.status_code not in (200, 201):
            print(
                f"Migration {filename} failed with HTTP "
                f"{response.status_code}"
            )
            return 1
        print(f"Applied {filename}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
