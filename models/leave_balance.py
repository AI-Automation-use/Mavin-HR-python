from dataclasses import dataclass, field

from data.base_entity import BaseEntity


@dataclass
class LeaveBalance(BaseEntity):
    EmpId: str = field(default="")
    Name: str = field(default="")
    EmployeeEmailId: str = field(default="")
    Policy: str = field(default="")
    FrozenLeaves: str = field(default="")
    ClosingBasketLeaveBalance: str = field(default="")
    BasketLeaveCredit: str = field(default="")
    BasketLeaveUtilised: str = field(default="")
    CarryForwardBasketLeaveBalance: str = field(default="")
    ClosingSickLeaveBalance: str = field(default="")
    SickLeaveCredit: str = field(default="")
    SickLeaveUtilised: str = field(default="")
    CarryForwardSickLeaveBalance: str = field(default="")

    def to_entity(self) -> dict:
        base = super().to_entity()
        base.update({
            "EmpId": self.EmpId,
            "Name": self.Name,
            "EmployeeEmailId": self.EmployeeEmailId,
            "Policy": self.Policy,
            "FrozenLeaves": self.FrozenLeaves,
            "ClosingBasketLeaveBalance": self.ClosingBasketLeaveBalance,
            "BasketLeaveCredit": self.BasketLeaveCredit,
            "BasketLeaveUtilised": self.BasketLeaveUtilised,
            "CarryForwardBasketLeaveBalance": self.CarryForwardBasketLeaveBalance,
            "ClosingSickLeaveBalance": self.ClosingSickLeaveBalance,
            "SickLeaveCredit": self.SickLeaveCredit,
            "SickLeaveUtilised": self.SickLeaveUtilised,
            "CarryForwardSickLeaveBalance": self.CarryForwardSickLeaveBalance,
        })
        return base

    @classmethod
    def from_entity(cls, entity: dict) -> "LeaveBalance":
        instance = super().from_entity(entity)
        instance.EmpId = entity.get("EmpId", "")
        instance.Name = entity.get("Name", "")
        instance.EmployeeEmailId = entity.get("EmployeeEmailId", "")
        instance.Policy = entity.get("Policy", "")
        instance.FrozenLeaves = entity.get("FrozenLeaves", "")
        instance.ClosingBasketLeaveBalance = entity.get("ClosingBasketLeaveBalance", "")
        instance.BasketLeaveCredit = entity.get("BasketLeaveCredit", "")
        instance.BasketLeaveUtilised = entity.get("BasketLeaveUtilised", "")
        instance.CarryForwardBasketLeaveBalance = entity.get("CarryForwardBasketLeaveBalance", "")
        instance.ClosingSickLeaveBalance = entity.get("ClosingSickLeaveBalance", "")
        instance.SickLeaveCredit = entity.get("SickLeaveCredit", "")
        instance.SickLeaveUtilised = entity.get("SickLeaveUtilised", "")
        instance.CarryForwardSickLeaveBalance = entity.get("CarryForwardSickLeaveBalance", "")
        return instance