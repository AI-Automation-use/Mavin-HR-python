"""
BirthdayService — Workflow E birthday & anniversary proactive notifications.

Mirrors the birthday/anniversary block inside TimeTriggerController.cs.

Flow:
    1. Load all employees for the given region.
    2. Convert UTC now → local date for that region (IANA / Windows tz map).
    3. Find employees whose DOB or DOJ matches today's month+day.
    4. Send proactive messages via ProactiveService.
    5. For birthdays: also notify the employee's reporting managers via Whizible.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from repositories.employee_repository import EmployeeRepository
from repositories.conversation_repository import ConversationRepository
from services.proactive_service import ProactiveService

logger = logging.getLogger(__name__)

# Birthday image (PNG base64) — same image as .NET; keep here so the service
# is self-contained. Truncated for readability; the actual value is the full
# base64 string from TimeTriggerController.cs.
BIRTHDAY_IMAGE_B64: Optional[str] = None  # Set at app startup from config / env var

# Map region name → IANA timezone
_TZ_MAP: Dict[str, str] = {
    "Australia": "Australia/Sydney",
    "Canada": "America/Toronto",
    "Denmark": "Europe/Copenhagen",
    "Germany": "Europe/Berlin",
    "India": "Asia/Kolkata",
    "Ireland": "Europe/Dublin",
    "Japan": "Asia/Tokyo",
    "Malaysia": "Asia/Kuala_Lumpur",
    "Mexico": "America/Mexico_City",
    "Singapore": "Asia/Singapore",
    "Sweden": "Europe/Stockholm",
    "United Kingdom": "Europe/London",
    "United States": "America/New_York",
}


def _local_date_for_region(utc_now: datetime, region: str) -> date:
    """Convert a UTC datetime to the local date for the given region."""
    try:
        import zoneinfo

        tz_name = _TZ_MAP.get(region)
        if tz_name:
            tz = zoneinfo.ZoneInfo(tz_name)
            return utc_now.astimezone(tz).date()
    except Exception as exc:
        logger.warning("Timezone conversion failed for %s: %s", region, exc)
    return utc_now.date()


class BirthdayService:
    def __init__(
        self,
        employee_repo: EmployeeRepository,
        convo_repo: ConversationRepository,
        proactive_svc: ProactiveService,
        whizible_token_url: str,
        whizible_allocation_url: str,
        whizible_username: str,
        whizible_password: str,
        birthday_image_b64: Optional[str] = None,
    ) -> None:
        self._employees = employee_repo
        self._convos = convo_repo
        self._proactive = proactive_svc
        self._whizible_token_url = whizible_token_url
        self._whizible_alloc_url = whizible_allocation_url
        self._whizible_user = whizible_username
        self._whizible_pass = whizible_password
        self._bday_image = birthday_image_b64 or BIRTHDAY_IMAGE_B64

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    async def run(self, region: str) -> Dict[str, int]:
        """
        Process birthdays and anniversaries for the given region.
        Returns counts: { "birthdays": N, "anniversaries": M }.
        """
        utc_now = datetime.now(timezone.utc)
        today = _local_date_for_region(utc_now, region)
        logger.info("Running birthday/anniversary check for %s, local date %s", region, today)

        all_employees = await self._employees.get_all()

        bday_count = await self._process_birthdays(all_employees, region, today, utc_now)
        anni_count = await self._process_anniversaries(all_employees, region, today, utc_now)

        return {"birthdays": bday_count, "anniversaries": anni_count}

    # ------------------------------------------------------------------
    # Birthdays
    # ------------------------------------------------------------------

    async def _process_birthdays(
        self,
        employees: List[Dict[str, Any]],
        region: str,
        today: date,
        utc_now: datetime,
    ) -> int:
        count = 0
        for emp in employees:
            if emp.get("EmployeeLocation", "") != region:
                continue
            local_today = _local_date_for_region(utc_now, emp.get("EmployeeLocation", region))
            dob_str = emp.get("EmployeeDOB", "")
            try:
                dob = date.fromisoformat(dob_str)
            except (ValueError, TypeError):
                continue
            if not (dob.month == local_today.month and dob.day == local_today.day):
                continue

            email = emp.get("EmployeeEmail")
            if not email:
                continue
            convo = await self._convos.get_by_email(email)
            if convo:
                name = convo.get("UserName", emp.get("EmployeeName", ""))
                msg = (
                    f"**Dear {name}**,\r\n\r\n"
                    "Many Happy Returns of the Day!\r\n\r\n"
                    "Birthdays are a new start, a fresh beginning,\r\n"
                    "and a time to pursue new endeavors with new goals.\r\n"
                    "Move forward with confidence and courage.\r\n"
                    "You're a very special person.\r\n"
                    "May today and all of your days be amazing!"
                )
                await self._proactive.send_message(convo, msg, self._bday_image, activity_type="BDY")
                count += 1

            # Notify reporting managers
            time_str = local_today.strftime("%d, %b")
            manager_emails = await self._get_manager_emails(
                emp.get("EmployeeId", ""), employees
            )
            emp_name = emp.get("EmployeeName", "")
            for mgr_email in manager_emails:
                mgr_convo = await self._convos.get_by_email(mgr_email)
                if mgr_convo:
                    mgr_name = mgr_convo.get("UserName", "")
                    mgr_msg = (
                        f"**Hi {mgr_name}**,\r\n\r\n"
                        f"This is a reminder that {time_str} is your reportee "
                        f"{emp_name}'s birthday. You may wish to extend your greetings. 🎉"
                    )
                    await self._proactive.send_message(mgr_convo, mgr_msg, activity_type="MGRINF")

        return count

    # ------------------------------------------------------------------
    # Anniversaries
    # ------------------------------------------------------------------

    async def _process_anniversaries(
        self,
        employees: List[Dict[str, Any]],
        region: str,
        today: date,
        utc_now: datetime,
    ) -> int:
        count = 0
        for emp in employees:
            if emp.get("EmployeeLocation", "") != region:
                continue
            local_today = _local_date_for_region(utc_now, emp.get("EmployeeLocation", region))
            doj_str = emp.get("EmployeeDOJ", "")
            try:
                doj = date.fromisoformat(doj_str)
            except (ValueError, TypeError):
                continue
            if not (doj.month == local_today.month and doj.day == local_today.day):
                continue

            email = emp.get("EmployeeEmail")
            if not email:
                continue
            convo = await self._convos.get_by_email(email)
            if convo:
                years = utc_now.year - doj.year
                name = convo.get("UserName", emp.get("EmployeeName", ""))
                msg = (
                    f"**Dear {name}**, "
                    f"Congratulations on your {years}-year work anniversary!"
                )
                await self._proactive.send_message(convo, msg, activity_type="JA")
                count += 1

        return count

    # ------------------------------------------------------------------
    # Whizible manager lookup
    # ------------------------------------------------------------------

    async def _get_manager_emails(
        self,
        emp_id: str,
        all_employees: List[Dict[str, Any]],
    ) -> List[str]:
        """Fetch reporting manager employee IDs from Whizible and resolve emails."""
        try:
            token = await self._get_whizible_token()
            if not token:
                return []
            data = await self._get_allocation(token, emp_id)
            manager_emails: List[str] = []
            for item in data.get("list", []):
                reporting_to_id = str(item.get("projectReportingTo", ""))
                matched = next(
                    (
                        e.get("EmployeeEmail")
                        for e in all_employees
                        if str(e.get("EmployeeId", "")) == reporting_to_id
                    ),
                    None,
                )
                if matched:
                    manager_emails.append(matched)
            return manager_emails
        except Exception as exc:
            logger.warning("Could not fetch manager for employee %s: %s", emp_id, exc)
            return []

    async def _get_whizible_token(self) -> Optional[str]:
        url = (
            f"{self._whizible_token_url}"
            f"?Username={self._whizible_user}&Password={self._whizible_pass}"
        )
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.json().get("token")

    async def _get_allocation(self, token: str, emp_code: str) -> Dict[str, Any]:
        url = f"{self._whizible_alloc_url}?EmployeeCode={emp_code}"
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                url, headers={"Authorization": f"Bearer {token}"}
            )
            resp.raise_for_status()
            return resp.json()
