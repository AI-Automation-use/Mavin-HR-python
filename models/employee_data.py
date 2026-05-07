from dataclasses import dataclass, field

from data.base_entity import BaseEntity


@dataclass
class EmployeeData(BaseEntity):
    EmployeeId: str = field(default="")
    EmployeeEmail: str = field(default="")
    EmployeeName: str = field(default="")
    EmployeeLocation: str = field(default="")
    EmployeeDOB: str = field(default="")
    EmployeeDOJ: str = field(default="")
    EmployeeType: str = field(default="")
    GroupCompany: str = field(default="")
    Grade: str = field(default="")
    OfficeState: str = field(default="")
    FunctionalArea: str = field(default="")
    BusinessUnit: str = field(default="")
    Gender: str = field(default="")

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "EmployeeId": self.EmployeeId,
            "EmployeeEmail": self.EmployeeEmail,
            "EmployeeName": self.EmployeeName,
            "EmployeeLocation": self.EmployeeLocation,
            "EmployeeDOB": self.EmployeeDOB,
            "EmployeeDOJ": self.EmployeeDOJ,
            "EmployeeType": self.EmployeeType,
            "GroupCompany": self.GroupCompany,
            "Grade": self.Grade,
            "OfficeState": self.OfficeState,
            "FunctionalArea": self.FunctionalArea,
            "BusinessUnit": self.BusinessUnit,
            "Gender": self.Gender,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "EmployeeData":
        instance = super().from_entity(entity)
        instance.EmployeeId = entity.get("EmployeeId", "")
        instance.EmployeeEmail = entity.get("EmployeeEmail", "")
        instance.EmployeeName = entity.get("EmployeeName", "")
        instance.EmployeeLocation = entity.get("EmployeeLocation", "")
        instance.EmployeeDOB = entity.get("EmployeeDOB", "")
        instance.EmployeeDOJ = entity.get("EmployeeDOJ", "")
        instance.EmployeeType = entity.get("EmployeeType", "")
        instance.GroupCompany = entity.get("GroupCompany", "")
        instance.Grade = entity.get("Grade", "")
        instance.OfficeState = entity.get("OfficeState", "")
        instance.FunctionalArea = entity.get("FunctionalArea", "")
        instance.BusinessUnit = entity.get("BusinessUnit", "")
        instance.Gender = entity.get("Gender", "")
        return instance