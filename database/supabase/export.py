"""CSV and SQL export utilities for the server-side Supabase client."""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import cast
from uuid import UUID

from supabase import Client

TABLE_NAMES = (
    "roles",
    "users",
    "user_roles",
    "customers",
    "leads",
    "conversations",
    "messages",
    "lead_activities",
    "products",
    "product_sources",
    "product_price_history",
    "crawl_jobs",
    "crawl_logs",
    "knowledge_documents",
    "analytics_events",
)


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    if isinstance(value, (datetime, date)):
        return f"'{value.isoformat()}'"
    if isinstance(value, UUID):
        return f"'{value}'"
    if isinstance(value, (dict, list)):
        json_value = json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return f"'{json_value.replace(chr(39), chr(39) * 2)}'::jsonb"
    if isinstance(value, str):
        return f"'{value.replace(chr(39), chr(39) * 2)}'"
    raise TypeError(f"Unsupported SQL export value type: {type(value).__name__}")


class SupabaseExporter:
    def __init__(self, client: Client) -> None:
        self.client = client

    def fetch_rows(self, table: str, page_size: int = 1000) -> list[dict[str, object]]:
        if table not in TABLE_NAMES:
            raise ValueError(f"Unsupported export table: {table}")

        rows: list[dict[str, object]] = []
        offset = 0
        while True:
            response = (
                self.client.table(table)
                .select("*")
                .range(offset, offset + page_size - 1)
                .execute()
            )
            page = cast(list[dict[str, object]], response.data)
            rows.extend(page)
            if len(page) < page_size:
                break
            offset += page_size
        return rows

    def export_csv(self, table: str, destination: Path) -> int:
        rows = self.fetch_rows(table)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("w", encoding="utf-8", newline="") as output:
            if rows:
                writer = csv.DictWriter(output, fieldnames=list(rows[0]))
                writer.writeheader()
                for row in rows:
                    writer.writerow(
                        {
                            key: _csv_value(value)
                            for key, value in row.items()
                        }
                    )
        return len(rows)

    def export_sql(self, table: str, destination: Path) -> int:
        rows = self.fetch_rows(table)
        destination.parent.mkdir(parents=True, exist_ok=True)
        output: list[str] = [
            "-- Server-side Supabase data export",
            f"-- Table: public.{table}",
            "BEGIN;",
        ]

        for row in rows:
            columns = ", ".join(row)
            values = ", ".join(sql_literal(value) for value in row.values())
            output.append(
                f"INSERT INTO public.{table} ({columns}) VALUES ({values}) "
                "ON CONFLICT DO NOTHING;"
            )

        output.append("COMMIT;")
        destination.write_text("\n".join(output) + "\n", encoding="utf-8")
        return len(rows)

    def export_all_csv(self, destination_dir: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        for table in TABLE_NAMES:
            counts[table] = self.export_csv(
                table,
                destination_dir / f"{table}.csv",
            )
        return counts

    def export_all_sql(self, destination: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        destination.parent.mkdir(parents=True, exist_ok=True)
        output: list[str] = [
            "-- Server-side Supabase data export",
            "BEGIN;",
        ]

        for table in TABLE_NAMES:
            rows = self.fetch_rows(table)
            counts[table] = len(rows)
            output.append(f"-- Table: public.{table}")
            for row in rows:
                columns = ", ".join(row)
                values = ", ".join(
                    sql_literal(value) for value in row.values()
                )
                output.append(
                    f"INSERT INTO public.{table} ({columns}) VALUES ({values}) "
                    "ON CONFLICT DO NOTHING;"
                )

        output.append("COMMIT;")
        destination.write_text("\n".join(output) + "\n", encoding="utf-8")
        return counts


def _csv_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text

