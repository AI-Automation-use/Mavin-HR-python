import uuid
from dataclasses import dataclass, field

from data.base_entity import BaseEntity


@dataclass
class RatingScaleData(BaseEntity):
    ScaleId: str = field(default="")
    ScaleName: str = field(default="")

    def __post_init__(self):
        self.partition_key = str(uuid.uuid4())
        self.row_key = str(uuid.uuid4())

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "ScaleId": self.ScaleId,
            "ScaleName": self.ScaleName,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "RatingScaleData":
        instance = super().from_entity(entity)
        instance.ScaleId = entity.get("ScaleId", "")
        instance.ScaleName = entity.get("ScaleName", "")
        return instance


@dataclass
class RatingChoices(BaseEntity):
    ChoiceId: str = field(default="")
    ScaleId: str = field(default="")
    ChoiceTitle: str = field(default="")
    ChoiceValue: str = field(default="")

    def __post_init__(self):
        self.partition_key = str(uuid.uuid4())
        self.row_key = str(uuid.uuid4())

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "ChoiceId": self.ChoiceId,
            "ScaleId": self.ScaleId,
            "ChoiceTitle": self.ChoiceTitle,
            "ChoiceValue": self.ChoiceValue,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "RatingChoices":
        instance = super().from_entity(entity)
        instance.ChoiceId = entity.get("ChoiceId", "")
        instance.ScaleId = entity.get("ScaleId", "")
        instance.ChoiceTitle = entity.get("ChoiceTitle", "")
        instance.ChoiceValue = entity.get("ChoiceValue", "")
        return instance