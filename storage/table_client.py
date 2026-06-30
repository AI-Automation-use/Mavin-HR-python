"""
Generic Azure Table Storage client.
Wraps the synchronous azure-data-tables SDK with asyncio.to_thread.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from azure.core.exceptions import ResourceNotFoundError
from azure.data.tables import TableServiceClient, UpdateMode


class TableClient:
    """
    One instance per table.

    Usage:
        client = TableClient(conn_str, "Consents")
        await client.upsert({"PartitionKey": ..., "RowKey": ..., ...})
    """

    def __init__(self, connection_string: str, table_name: str) -> None:
        self._table_name = table_name
        service = TableServiceClient.from_connection_string(connection_string)
        self._client = service.get_table_client(table_name=table_name)
        # Auto-create table if it does not exist
        try:
            self._client.create_table()
        except Exception:
            pass  # already exists

    # ------------------------------------------------------------------
    # READ
    # ------------------------------------------------------------------

    async def get_all(self) -> List[Dict[str, Any]]:
        return await asyncio.to_thread(lambda: list(self._client.list_entities()))

    async def get_by_partition(self, partition_key: str) -> List[Dict[str, Any]]:
        filt = f"PartitionKey eq '{partition_key}'"
        return await asyncio.to_thread(
            lambda: list(self._client.query_entities(query_filter=filt))
        )

    async def get(self, partition_key: str, row_key: str) -> Optional[Dict[str, Any]]:
        try:
            return await asyncio.to_thread(
                lambda: self._client.get_entity(
                    partition_key=partition_key, row_key=row_key
                )
            )
        except ResourceNotFoundError:
            return None

    # ------------------------------------------------------------------
    # WRITE
    # ------------------------------------------------------------------

    async def upsert(self, entity: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Insert-or-merge, returns the refreshed entity."""
        try:
            await asyncio.to_thread(
                lambda: self._client.upsert_entity(entity=entity, mode=UpdateMode.MERGE)
            )
            return await self.get(entity["PartitionKey"], entity["RowKey"])
        except Exception as exc:
            import logging
            logging.getLogger(__name__).error("TableClient.upsert error: %s", exc)
            return None

    # ------------------------------------------------------------------
    # DELETE
    # ------------------------------------------------------------------

    async def delete(self, partition_key: str, row_key: str) -> bool:
        await asyncio.to_thread(
            lambda: self._client.delete_entity(
                partition_key=partition_key, row_key=row_key
            )
        )
        return True
