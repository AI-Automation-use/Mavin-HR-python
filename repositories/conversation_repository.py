"""
ConversationReferences table — mirrors CreateOrUpdateConversationItems() in HRBot.cs.

Table name  : ConversationReferenceItemss   (matches .NET auto-pluralisation)
PartitionKey: "Employee_{email}"
RowKey      : "Employee_{email}"
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from storage.table_client import TableClient


class ConversationRepository:
    TABLE = "ConversationReferenceItemss"

    def __init__(self, connection_string: str) -> None:
        self._db = TableClient(connection_string, self.TABLE)

    async def upsert(
        self,
        email: str,
        name: str,
        conversation_id: str,
        service_url: str,
        channel_id: str,
    ) -> None:
        """
        Create or update the single conversation reference row for this user.
        The email is used as both PartitionKey and RowKey (prefixed 'Employee_').
        """
        pk = f"Employee_{email}"
        existing = await self._db.get(pk, pk)

        entity: Dict[str, Any] = {
            "PartitionKey": pk,
            "RowKey": pk,
            "UserEmail": email,
            "UserName": name,
            "ConversationId": conversation_id,
            "ConversationUrl": service_url,
            "ChannelId": channel_id,
        }

        if existing:
            # Only overwrite the mutable fields, preserve the rest
            existing.update(
                {
                    "ConversationId": conversation_id,
                    "ConversationUrl": service_url,
                    "ChannelId": channel_id,
                    "UserName": name,
                }
            )
            await self._db.upsert(existing)
        else:
            await self._db.upsert(entity)

    async def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        # Mirroring C# behavior: retrieve all entries and find the first matching UserEmail case-insensitively
        rows = await self._db.get_all()
        email_lower = email.lower().strip()
        return next(
            (r for r in rows if r.get("UserEmail", "").lower().strip() == email_lower),
            None,
        )