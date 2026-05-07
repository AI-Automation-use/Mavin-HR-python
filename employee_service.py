from typing import Generic, List, Optional, TypeVar
from data.table_repository import TableRepository
from models.employee_data import EmployeeData
from models.conversation_reference_items import ConversationReferenceItems
from models.leave_balance import LeaveBalance

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Stub repository – wire up to your actual Azure Table Storage client
# ---------------------------------------------------------------------------




# ---------------------------------------------------------------------------
# EmployeeService
# ---------------------------------------------------------------------------

class EmployeeService:
    def __init__(self, configuration):
        self._configuration = configuration
        self._employeeRepo: TableRepository = TableRepository(EmployeeData, configuration)
        self._convoData: TableRepository = TableRepository(ConversationReferenceItems, configuration)
        self._leaveRepo: TableRepository = TableRepository(LeaveBalance, configuration)

    async def GetEmployeeDataByMail(self, mail: str):
        employees = await self._employeeRepo.get_all()
        if not employees:
            return None
        employee = next(
            (x for x in employees if x.EmployeeEmail and x.EmployeeEmail.lower() == mail.lower()),
            None
        )
        return employee

    async def GetConversationRefferenceByEmail(self, mail: str):
        convoData = await self._convoData.get_all()
        if not convoData:
            return None
        convorefference = next(
            (x for x in convoData if x.user_email and x.user_email.lower() == mail.lower()),
            None
        )
        return convorefference

    async def GetAllConvorefferenceItemsAsync(self):
        return await self._convoData.get_all()

    async def GetLeaveBalance(self, mail: str):
        leaveData = await self._leaveRepo.get_all()
        if not leaveData:
            return None
        leaveDetails = next(
            (x for x in leaveData if x.EmployeeEmailId and x.EmployeeEmailId.lower() == mail.lower()),
            None
        )
        return leaveDetails