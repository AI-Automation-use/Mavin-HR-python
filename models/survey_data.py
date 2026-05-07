import uuid
from dataclasses import dataclass, field
from datetime import datetime

from typing import Optional

from data.base_entity import BaseEntity
from models.card_type import Card_Type



@dataclass
class SurveyData(BaseEntity):
    Question: str = field(default="")
    QuestionType: str = field(default="")
    ID: int = field(default=0)
    Category: str = field(default="")
    CardType: Optional[Card_Type] = field(default=None)
    ScaleID: str = field(default="")

    def __post_init__(self):
        self.partition_key = str(uuid.uuid4())
        self.row_key = f"{self.partition_key} Questions"

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "Question": self.Question,
            "QuestionType": self.QuestionType,
            "ID": self.ID,
            "Category": self.Category,
            "CardType": self.CardType.value if self.CardType else None,
            "ScaleID": self.ScaleID,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "SurveyData":
        instance = super().from_entity(entity)
        instance.Question = entity.get("Question", "")
        instance.QuestionType = entity.get("QuestionType", "")
        instance.ID = entity.get("ID", 0)
        instance.Category = entity.get("Category", "")
        card_type_val = entity.get("CardType")
        instance.CardType = Card_Type(card_type_val) if card_type_val else None
        instance.ScaleID = entity.get("ScaleID", "")
        return instance


@dataclass
class SEMSurveyData(BaseEntity):
    Questions: str = field(default="")
    QuestionType: str = field(default="")
    ID: int = field(default=0)

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "Questions": self.Questions,
            "QuestionType": self.QuestionType,
            "ID": self.ID,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "SEMSurveyData":
        instance = super().from_entity(entity)
        instance.Questions = entity.get("Questions", "")
        instance.QuestionType = entity.get("QuestionType", "")
        instance.ID = entity.get("ID", 0)
        return instance