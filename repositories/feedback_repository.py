"""
MavinFeedBackAndRequestss table — the production audit log.

Table name  : MavinFeedBackAndRequestss   (matches .NET naming)
PartitionKey: chat_id  (a "{guid}_{email}" composite)
RowKey      : guid per row
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from storage.table_client import TableClient


class FeedbackRepository:
    TABLE = "MavinFeedBackAndRequestss"

    def __init__(self, connection_string: str) -> None:
        self._db = TableClient(connection_string, self.TABLE)

    def build_entity(
        self,
        chat_id: str,
        user_email: str,
        user_name: str,
        question: str,
        answer: str,
        time_elapsed: int,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "PartitionKey": chat_id,
            "RowKey": str(uuid.uuid4()),
            "UserEmail": user_email,
            "UserName": user_name,
            "UserQuestion": question,
            "AIResponse": answer,
            "LikedOrDisLiked": "",
            "CustomComment": "",
            "Rating": "",
            "chat_id": chat_id,
            "TimeElapsed": time_elapsed,
            "CreatedDate": now.strftime("%d/%m/%Y"),
            "CreatedTime": now.strftime("%H:%M:%S"),
        }

    async def insert(self, entity: Dict[str, Any]) -> None:
        await self._db.upsert(entity)

    async def get_by_chat_id(self, chat_id: str) -> List[Dict[str, Any]]:
        return await self._db.get_by_partition(chat_id)

    async def update_feedback(
        self,
        chat_id: str,
        like_dislike: str,
        rating: str,
        comment: str,
    ) -> None:
        """Update all rows under chat_id with the submitted feedback values."""
        rows = await self.get_by_chat_id(chat_id)
        for row in rows:
            row["LikedOrDisLiked"] = like_dislike
            row["Rating"] = rating
            row["CustomComment"] = comment
            await self._db.upsert(row)
