"""
Consents table — mirrors _repoConsent in HRBot.cs.

Table name  : Consents
PartitionKey: email
RowKey      : email  (simplified — the .NET code uses a Guid RowKey but only
              ever looks up by partition, so we just use email for both to
              make get/update O(1).)
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from storage.table_client import TableClient


class ConsentRepository:
    TABLE = "Consents"

    def __init__(self, connection_string: str) -> None:
        self._db = TableClient(connection_string, self.TABLE)

    async def get(self, email: str) -> Optional[Dict[str, Any]]:
        return await self._db.get(email, email)

    async def has_consented(self, email: str) -> bool:
        row = await self.get(email)
        return row is not None and str(row.get("concent", "false")).lower() == "true"

    async def upsert(self, email: str, username: str, consented: bool) -> None:
        await self._db.upsert(
            {
                "PartitionKey": email,
                "RowKey": email,
                "concent": "true" if consented else "false",
                "username": username,
            }
        )
