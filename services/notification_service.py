from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from repositories.conversation_repository import ConversationRepository
from services.proactive_service import ProactiveService

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(
        self,
        convo_repo: ConversationRepository,
        proactive_svc: ProactiveService,
    ) -> None:
        self._convos = convo_repo
        self._proactive = proactive_svc

    async def send_notification_message(
        self, employee_emails: List[str], message: str
    ) -> Dict[str, int]:
        """
        Send personalized notification messages to a list of employee emails (Workflow F).
        Returns counts: { "sent_count": N, "failed_count": M }.
        """
        if not employee_emails:
            logger.warning("No employee emails provided.")
            return {"sent_count": 0, "failed_count": 0}

        # Fetch all conversation references from the DB
        convo_items = await self._convos._db.get_all()

        sent_count = 0
        failed_count = 0

        for email in employee_emails:
            if not email or not email.strip():
                logger.warning("Empty or whitespace email encountered in the list.")
                continue

            email_clean = email.lower().strip()
            # Find the matching conversation reference item case-insensitively
            convo_item = next(
                (r for r in convo_items if r.get("UserEmail", "").lower().strip() == email_clean),
                None,
            )

            if convo_item:
                user_name = convo_item.get("UserName", "")
                # Personalize the message by replacing [EmployeeName] with user's name
                personalized_message = message.replace("[EmployeeName]", user_name)

                # Send proactive message
                success = await self._proactive.send_message(convo_item, personalized_message, activity_type="Notification")
                if success:
                    sent_count += 1
                    logger.info("Notification sent to %s", convo_item.get("UserEmail"))
                else:
                    failed_count += 1
                    logger.warning("Failed to send notification to %s", convo_item.get("UserEmail"))
            else:
                failed_count += 1
                logger.warning("ConvoItem not found for email: %s", email)

        return {"sent_count": sent_count, "failed_count": failed_count}
