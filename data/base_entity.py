from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class BaseEntity:
    partition_key: str = field(default=None, metadata={"json_ignore": True})
    row_key: str = field(default=None, metadata={"json_ignore": True})
    timestamp: Optional[datetime] = field(default=None, metadata={"json_ignore": True})
    etag: Optional[str] = field(default=None, metadata={"json_ignore": True})

    def to_entity(self) -> dict:
        """Convert to Azure Table Storage entity dict"""
        return {
            "PartitionKey": self.partition_key,
            "RowKey": self.row_key,
        }

    @classmethod
    def from_entity(cls, entity: dict):
        """Create instance from Azure Table Storage entity"""
        instance = cls()
        instance.partition_key = entity.get("PartitionKey")
        instance.row_key = entity.get("RowKey")
        instance.timestamp = entity.get("Timestamp")
        instance.etag = entity.get("etag")
        return instance