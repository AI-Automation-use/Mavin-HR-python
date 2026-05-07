import uuid
from dataclasses import dataclass, field
from typing import Optional, List

from data.base_entity import BaseEntity


@dataclass
class SurveyResponse(BaseEntity):
    EmployeeEmail: str = field(default="")
    SurveType: str = field(default="")
    EmployeeName: str = field(default="")
    SurveyId: int = field(default=0)
    UserResponse: str = field(default="")
    SurveyCategory: str = field(default="")
    SubmissionDate: str = field(default="")
    SubmissionTime: str = field(default="")

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "EmployeeEmail": self.EmployeeEmail,
            "SurveType": self.SurveType,
            "EmployeeName": self.EmployeeName,
            "SurveyId": self.SurveyId,
            "UserResponse": self.UserResponse,
            "SurveyCategory": self.SurveyCategory,
            "SubmissionDate": self.SubmissionDate,
            "SubmissionTime": self.SubmissionTime,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "SurveyResponse":
        instance = super().from_entity(entity)
        instance.EmployeeEmail = entity.get("EmployeeEmail", "")
        instance.SurveType = entity.get("SurveType", "")
        instance.EmployeeName = entity.get("EmployeeName", "")
        instance.SurveyId = entity.get("SurveyId", 0)
        instance.UserResponse = entity.get("UserResponse", "")
        instance.SurveyCategory = entity.get("SurveyCategory", "")
        instance.SubmissionDate = entity.get("SubmissionDate", "")
        instance.SubmissionTime = entity.get("SubmissionTime", "")
        return instance


@dataclass
class SurveyQuestionResponse:
    Question: str = field(default="")
    Response: str = field(default="")


@dataclass
class AggregatedSurveyResponse:
    EmployeeId: str = field(default="")
    EmployeeName: str = field(default="")
    EmployeeEmail: str = field(default="")
    EmployeeLocation: str = field(default="")
    EmployeeType: str = field(default="")
    Band: str = field(default="")
    SurveyCategory: str = field(default="")
    SubmissionDate: str = field(default="")
    DateOfJoining: str = field(default="")
    GroupCompany: str = field(default="")
    Department: str = field(default="")
    Responses: List[SurveyQuestionResponse] = field(default_factory=list)
    SubmissionTime: str = field(default="")