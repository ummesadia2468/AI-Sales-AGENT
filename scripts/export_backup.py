"""Create server-side CSV or SQL backups from Supabase."""

from __future__ import annotations

import argparse
from pathlib import Path

from database.supabase.client import SupabaseClient
from database.supabase.export import TABLE_NAMES, SupabaseExporter


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export Supabase application data using the backend service role",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "sql", "all"),
        default="all",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("backups"),
    )
    parser.add_argument(
        "--table",
        choices=TABLE_NAMES,
        help="Export only one table",
    )
    args = parser.parse_args()

    exporter = SupabaseExporter(SupabaseClient().create())
    selected_tables = (args.table,) if args.table else TABLE_NAMES

    if args.format in ("csv", "all"):
        csv_dir = args.output / "csv"
        for table in selected_tables:
            count = exporter.export_csv(table, csv_dir / f"{table}.csv")
            print(f"{table}: exported {count} rows to CSV")

    if args.format in ("sql", "all"):
        if args.table:
            sql_path = args.output / f"{args.table}.sql"
            count = exporter.export_sql(args.table, sql_path)
            print(f"{args.table}: exported {count} rows to SQL")
        else:
            sql_path = args.output / "supabase_data.sql"
            counts = exporter.export_all_sql(sql_path)
            total = sum(counts.values())
            print(f"exported {total} rows to SQL")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

