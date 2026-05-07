from dataclasses import dataclass, field
from data.base_entity import BaseEntity


@dataclass
class ConversationReferenceItems(BaseEntity):
    channel_id: str = None
    conversation_id: str = None
    conversation_url: str = None
    user_name: str = None
    user_email: str = None

    def to_entity(self) -> dict:
        entity = super().to_entity()
        entity.update({
            "ChannelId": self.channel_id,
            "ConversationId": self.conversation_id,
            "ConversationUrl": self.conversation_url,
            "UserName": self.user_name,
            "UserEmail": self.user_email,
        })
        return entity

    @classmethod
    def from_entity(cls, entity: dict):
        instance = super().from_entity(entity)
        instance.channel_id = entity.get("ChannelId")
        instance.conversation_id = entity.get("ConversationId")
        instance.conversation_url = entity.get("ConversationUrl")
        instance.user_name = entity.get("UserName")
        instance.user_email = entity.get("UserEmail")
        return instance


@dataclass
class UserSurveyState:
    CurrentSurveyIndex: int = field(default=0)


@dataclass
class SurveyState(BaseEntity):
    CurrentSurveyIndex: int = field(default=0)
    ConversationId: str = field(default="")
    UserEmail: str = field(default="")
    SurveyType: str = field(default="")
    IsSubmitted: bool = field(default=False)
    ActivityId: str = field(default="")
    MessageId: str = field(default="")
    SurveyCategory: str = field(default="")

    def to_entity(self) -> dict:
        entity = super().to_entity()
        entity.update({
            "CurrentSurveyIndex": self.CurrentSurveyIndex,
            "ConversationId": self.ConversationId,
            "UserEmail": self.UserEmail,
            "SurveyType": self.SurveyType,
            "IsSubmitted": self.IsSubmitted,
            "ActivityId": self.ActivityId,
            "MessageId": self.MessageId,
            "SurveyCategory": self.SurveyCategory,
        })
        return entity

    @classmethod
    def from_entity(cls, entity: dict) -> "SurveyState":
        instance = super().from_entity(entity)
        instance.CurrentSurveyIndex = entity.get("CurrentSurveyIndex", 0)
        instance.ConversationId = entity.get("ConversationId", "")
        instance.UserEmail = entity.get("UserEmail", "")
        instance.SurveyType = entity.get("SurveyType", "")
        instance.IsSubmitted = entity.get("IsSubmitted", False)
        instance.ActivityId = entity.get("ActivityId", "")
        instance.MessageId = entity.get("MessageId", "")
        instance.SurveyCategory = entity.get("SurveyCategory", "")
        return instance