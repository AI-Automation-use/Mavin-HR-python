import uuid
from dataclasses import dataclass, field
from typing import Optional

from data.base_entity import BaseEntity
from models.trigger_type import Trigger_Type  # assuming TriggerType is defined in its own module


@dataclass
class SurveyTriggerConfig(BaseEntity):
    Id: str = field(default="")
    SurveyCategory: str = field(default="")
    DaysAfterJoining: int = field(default=0)
    TriggerType: Optional[Trigger_Type] = field(default=None)  # renamed to avoid conflict with TriggerType class
    WelcomeMessage: str = field(default="")

    def __post_init__(self):
        self.partition_key = "SurveyConfigs"
        self.row_key = f"{self.partition_key}_{uuid.uuid4()}"

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "Id": self.Id,
            "SurveyCategory": self.SurveyCategory,
            "DaysAfterJoining": self.DaysAfterJoining,
            "Type": self.trigger_type.value if self.trigger_type else None,
            "WelcomeMessage": self.WelcomeMessage,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "SurveyTriggerConfig":
        instance = super().from_entity(entity)
        instance.Id = entity.get("Id", "")
        instance.SurveyCategory = entity.get("SurveyCategory", "")
        instance.DaysAfterJoining = entity.get("DaysAfterJoining", 0)
        trigger_type_val = entity.get("Type")
        instance.trigger_type = Trigger_Type(trigger_type_val) if trigger_type_val else None
        instance.WelcomeMessage = entity.get("WelcomeMessage", "")
        return instance