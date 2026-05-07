from data.base_entity import BaseEntity
import uuid
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class MavinFeedbackAndRequests(BaseEntity):
    """Model for Mavin feedback and requests."""
    
    activity_id: Optional[str] = None
    user_email: Optional[str] = None
    user_question: Optional[str] = None
    ai_response: Optional[str] = None
    liked_or_disliked: Optional[str] = None
    custom_comment: Optional[str] = None
    rating: Optional[str] = None
    chat_id: Optional[str] = None
    time_elapsed: Optional[int] = None
    user_name: Optional[str] = None
    created_date: Optional[str] = None
    created_time: Optional[str] = None
    
    def __post_init__(self):
        """Initialize RowKey and PartitionKey after dataclass initialization."""
        super().__init__()
        if self.chat_id is not None:
            self.row_key = str(uuid.uuid4())
            self.partition_key = self.chat_id