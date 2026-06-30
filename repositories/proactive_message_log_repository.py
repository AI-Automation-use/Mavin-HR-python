from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict

from storage.table_client import TableClient


class ProactiveMessageLogRepository:
    TABLE = "ProactiveMessageActivityLogs"

    def __init__(self, connection_string: str) -> None:
        self._db = TableClient(connection_string, self.TABLE)

    async def insert_log(
        self,
        conversation_id: str,
        email: str,
        activity_type: str,
        is_delivered: bool = True,
    ) -> None:
        """Log a proactive message event to ProactiveMessageActivityLogs table."""
        now = datetime.now()
        date_str = now.strftime("%m/%d/%Y")
        time_str = now.strftime("%H:%M:%S")

        entity: Dict[str, Any] = {
            "PartitionKey": conversation_id,
            "RowKey": conversation_id,
            "ActivityId": str(uuid.uuid4()),
            "UserEmail": email,
            "ActivityType": activity_type,
            "IsDelivered": is_delivered,
            "SubmissionDate": date_str,
            "SubmissionTime": time_str,
        }
        await self._db.upsert(entity)
