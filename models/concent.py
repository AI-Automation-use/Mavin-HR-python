from data.base_entity import BaseEntity
import uuid
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class Consent(BaseEntity):
    """Model for user consent."""
    
    email: Optional[str] = field(default=None, repr=False)
    concent: Optional[str] = None
    username: Optional[str] = None
    
    def __post_init__(self):
        """Initialize RowKey and PartitionKey after dataclass initialization."""
        super().__init__()
        
        if self.email is not None:
            self.row_key = str(uuid.uuid4())
            self.partition_key = self.email