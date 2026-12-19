"""Database health and usage monitoring via server-only Supabase RPCs."""

from dataclasses import dataclass
from typing import cast

from supabase import Client

from database.supabase.client import SupabaseClient


@dataclass
class DatabaseMonitor:
    client: Client | None = None

    def _client(self) -> Client:
        return self.client or SupabaseClient().create()

    def health(self) -> dict[str, object]:
        response = self._client().rpc("get_database_health").execute()
        rows = cast(list[dict[str, object]], response.data)
        if not rows:
            raise RuntimeError("Database health RPC returned no rows")
        return rows[0]

    def usage(self) -> list[dict[str, object]]:
        response = self._client().rpc("get_database_usage").execute()
        return cast(list[dict[str, object]], response.data)

