from typing import Optional, List

from data.table_repository import TableRepository
from models.employee_data import EmployeeData
from models.conversation_reference_items import ConversationReferenceItems
from models.leave_balance import LeaveBalance
from config import DefaultConfig


class EmployeeService:
    def __init__(self, config: DefaultConfig):
        self._employee_repo = TableRepository(EmployeeData, config)
        self._convo_data = TableRepository(ConversationReferenceItems,config)
        self._leave_repo = TableRepository(LeaveBalance, config)

    async def get_employee_data_by_mail(self, mail: str) -> Optional[EmployeeData]:
        employees = await self._employee_repo.get_all()
        if not employees:
            return None
        return next(
            (x for x in employees if x.EmployeeEmail and x.EmployeeEmail.lower() == mail.lower()),
            None
        )

    async def get_conversation_reference_by_email(self, mail: str) -> Optional[ConversationReferenceItems]:
        convo_data = await self._convo_data.get_all()
        if not convo_data:
            return None
        return next(
            (x for x in convo_data if x.UserEmail and x.UserEmail.lower() == mail.lower()),
            None
        )

    async def get_all_convo_reference_items_async(self) -> List[ConversationReferenceItems]:
        return await self._convo_data.get_all()

    async def get_leave_balance(self, mail: str) -> Optional[LeaveBalance]:
        leave_data = await self._leave_repo.get_all()
        if not leave_data:
            return None
        return next(
            (x for x in leave_data if x.EmployeeEmailId and x.EmployeeEmailId.lower() == mail.lower()),
            None
        )