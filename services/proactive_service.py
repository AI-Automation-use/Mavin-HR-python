"""
ProactiveService — mirrors SendProactiveMessageAsync() in HRBot.cs.

Uses BotFrameworkAdapter.continue_conversation() to push a message into an
existing conversation without waiting for a user message first.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Callable, Coroutine, Dict, Optional

from botbuilder.core import BotFrameworkAdapter, TurnContext
from botbuilder.schema import (
    Activity,
    Attachment,
    ConversationAccount,
    ConversationReference,
    ChannelAccount,
)

from cards.adaptive_cards import (
    proactive_text_card,
    proactive_image_card,
    to_attachment,
)

from repositories.proactive_message_log_repository import ProactiveMessageLogRepository

logger = logging.getLogger(__name__)


def _html_to_markdown(html_text: str) -> str:
    if not html_text:
        return ""
    # 1. Convert <br>, <br/>, <br /> to newline \n
    text = re.sub(r'<br\s*/?>', '\n', html_text)
    # 2. Convert <a href="URL">TEXT</a> or <a href='URL'>TEXT</a> to [TEXT](URL)
    text = re.sub(r'<a\s+[^>]*href=[\'"]([^\'"]+)[\'"][^>]*>(.*?)</a>', r'[\2](\1)', text)
    # 3. Convert <b> or <strong> tags to **
    text = re.sub(r'<(b|strong)>(.*?)</\1>', r'**\2**', text)
    # 4. Convert <i> or <em> tags to *
    text = re.sub(r'<(i|em)>(.*?)</\1>', r'*\2*', text)
    return text


class ProactiveService:
    def __init__(self, adapter: BotFrameworkAdapter, app_id: str, connection_string: Optional[str] = None) -> None:
        self._adapter = adapter
        self._app_id = app_id
        self._log_repo = (
            ProactiveMessageLogRepository(connection_string)
            if connection_string
            else None
        )

    def _build_reference(self, convo_row: Dict[str, Any]) -> ConversationReference:
        """Reconstruct a ConversationReference from a stored table row."""
        return ConversationReference(
            bot=ChannelAccount(id=convo_row.get("ChannelId", "")),
            conversation=ConversationAccount(id=convo_row.get("ConversationId", "")),
            service_url=convo_row.get("ConversationUrl", ""),
        )

    async def send_message(
        self,
        convo_row: Dict[str, Any],
        text: str,
        base64_image: Optional[str] = None,
        activity_type: str = "Notification",
    ) -> bool:
        """
        Send a proactive message (text-only or with a birthday image).

        Args:
            convo_row: A row from ConversationReferenceItemss table.
            text: The message text (supports Markdown bold via **).
            base64_image: Optional base64-encoded PNG; if provided, a hero card
                          with the image is sent instead of a plain text card.

        Returns:
            True on success, False on failure.
        """
        reference = self._build_reference(convo_row)

        async def callback(turn_context: TurnContext) -> None:
            markdown_text = _html_to_markdown(text)
            if base64_image:
                card = proactive_image_card(markdown_text, base64_image)
            else:
                card = proactive_text_card(markdown_text)

            attachment = to_attachment(card)
            activity = Activity(
                type="message",
                attachments=[attachment],
            )
            await turn_context.send_activity(activity)

        try:
            await self._adapter.continue_conversation(
                reference, callback, self._app_id
            )
            if self._log_repo:
                try:
                    await self._log_repo.insert_log(
                        conversation_id=convo_row.get("ConversationId", ""),
                        email=convo_row.get("UserEmail", ""),
                        activity_type=activity_type,
                        is_delivered=True,
                    )
                except Exception as log_exc:
                    logger.warning("Could not write proactive message log: %s", log_exc)
            return True
        except Exception as exc:
            logger.error(
                "ProactiveService.send_message failed for %s: %s",
                convo_row.get("UserEmail", "?"),
                exc,
            )
            return False
