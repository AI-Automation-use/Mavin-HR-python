from data.base_entity import BaseEntity
from typing import Optional
from dataclasses import dataclass


@dataclass
class ProactiveMessageActivityLog(BaseEntity):
    """Model for proactive message activity logs."""
    
    activity_id: Optional[str] = None
    activity_type: Optional[str] = None
    user_email: Optional[str] = None
    is_delivered: bool = False
    submission_date: Optional[str] = None
    submission_time: Optional[str] = None
    
    def __post_init__(self):
        """Initialize base entity after dataclass initialization."""
        super().__init__()