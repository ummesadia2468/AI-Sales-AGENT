"""Offline setup checks for repository structure and Python syntax."""

from __future__ import annotations

import compileall
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    ".env.example",
    ".gitignore",
    "requirements.txt",
    "pyproject.toml",
    "README.md",
    "backend/app/main.py",
    "ai_services/ollama/client.py",
    "crawlers/texitech/crawler.py",
    "crawlers/tshop/crawler.py",
    "crawlers/tshop/extractor.py",
    "catalogue/service.py",
    "catalogue/repository.py",
    "database/supabase/migrations/001_supabase_primary.sql",
    "database/supabase/migrations/002_row_level_security.sql",
    "database/supabase/migrations/003_monitoring.sql",
    "database/supabase/migrations/004_tshop_price_history.sql",
    "database/supabase/migrations/005_inquiry_integration.sql",
    "database/supabase/migrations/006_admin_indexes.sql",
    "database/supabase/migrations/007_data_retention.sql",
    "database/supabase/export.py",
    "database/supabase/monitor.py",
    "auth/roles.py",
    "frontend/widget/widget.js",
    "dashboard/package.json",
    "tests/conftest.py",
    "docs/ARCHITECTURE.md",
    "docs/DATABASE_SCHEMA.md",
    "docs/TSHOP_CATALOGUE.md",
    "docs/PRODUCTION_DEPLOYMENT.md",
    "docs/WORDPRESS_EMBED.md",
    "docs/USER_GUIDE.md",
    "docs/ADMIN_CEO_ONBOARDING.md",
    "docs/TECHNICAL_HANDOVER.md",
]


def main() -> int:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    if missing:
        print("Missing required files:")
        print("\n".join(f"- {path}" for path in missing))
        return 1

    if not compileall.compile_dir(str(ROOT), quiet=1, force=True):
        print("Python syntax compilation failed")
        return 1

    for path in (ROOT / "frontend").rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if "SUPABASE_SERVICE_ROLE_KEY" in text or "service_role" in text:
                print(f"Private key marker found in public frontend: {path}")
                return 1

    print("Setup checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

