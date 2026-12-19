"""Database export utility tests."""

import pytest

from database.supabase.export import _csv_value, sql_literal


@pytest.mark.unit
def test_sql_literal_escapes_strings_and_json() -> None:
    assert sql_literal("O'Reilly") == "'O''Reilly'"
    assert sql_literal({"status": "new"}) == "'{\"status\":\"new\"}'::jsonb"


@pytest.mark.unit
@pytest.mark.parametrize("value", ["=SUM(A1:A2)", "+cmd", "-2+3", "@SUM(A1)", "\t=1"])
def test_csv_export_neutralizes_spreadsheet_formulas(value: str) -> None:
    exported = _csv_value(value)
    assert exported.startswith("'")

