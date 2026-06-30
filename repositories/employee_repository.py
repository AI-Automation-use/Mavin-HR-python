"""
EmployeeDatas table — mirrors EmployeeService.cs lookups.

Table name  : EmployeeDatas
Columns     : EmployeeId, EmployeeEmail, EmployeeName, EmployeeLocation,
              EmployeeDOB (yyyy-MM-dd), EmployeeDOJ (yyyy-MM-dd),
              EmployeeType, GroupCompany, ...
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from storage.table_client import TableClient


class EmployeeRepository:
    TABLE = "EmployeeDatas"

    def __init__(self, connection_string: str) -> None:
        self._db = TableClient(connection_string, self.TABLE)

    async def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        rows = await self._db.get_all()
        email_lower = email.lower()
        return next(
            (r for r in rows if r.get("EmployeeEmail", "").lower() == email_lower),
            None,
        )

    async def get_birthdays_today(self, region: str, today: date) -> List[Dict[str, Any]]:
        rows = await self._db.get_all()
        results = []
        for r in rows:
            if r.get("EmployeeLocation", "") != region:
                continue
            dob_str = r.get("EmployeeDOB", "")
            try:
                dob = date.fromisoformat(dob_str)
                if dob.month == today.month and dob.day == today.day:
                    results.append(r)
            except (ValueError, TypeError):
                pass
        return results

    async def get_anniversaries_today(self, region: str, today: date) -> List[Dict[str, Any]]:
        rows = await self._db.get_all()
        results = []
        for r in rows:
            if r.get("EmployeeLocation", "") != region:
                continue
            doj_str = r.get("EmployeeDOJ", "")
            try:
                doj = date.fromisoformat(doj_str)
                if doj.month == today.month and doj.day == today.day:
                    results.append(r)
            except (ValueError, TypeError):
                pass
        return results

    async def get_all(self) -> List[Dict[str, Any]]:
        return await self._db.get_all()
