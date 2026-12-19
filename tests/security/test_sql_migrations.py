"""PostgreSQL migration syntax tests."""

from pathlib import Path
from subprocess import run

import pytest


@pytest.mark.security
@pytest.mark.parametrize(
    "migration",
    [
        "001_supabase_primary.sql",
        "002_row_level_security.sql",
        "003_monitoring.sql",
        "004_tshop_price_history.sql",
    ],
)
def test_migration_parses_as_postgres(migration: str) -> None:
    path = Path("database/supabase/migrations") / migration
    result = run(
        [
            "python",
            "-m",
            "sqlfluff",
            "parse",
            str(path),
            "--dialect",
            "postgres",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr or result.stdout

