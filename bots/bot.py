"""
HRBot — Workflow A implementation.

Full message pipeline:
    User message
        → typing indicator
        → get Teams user profile (email, name)
        → save ConversationReference
        → check turnContext.activity.value  (card submissions)
            • submitAgreement  → upsert Consent table
            • submitFeedback   → update MavinFeedBackAndRequestss table
        → plain text message
            → check consent
                → No  → send disclaimer card
                → Yes → call RAG (Azure OpenAI file_search)
                          → send answer
                          → append feedback card
                          → store in MavinFeedBackAndRequestss
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from botbuilder.core import ActivityHandler, TurnContext
from botbuilder.core.teams import TeamsInfo
from botbuilder.schema import Activity, ActivityTypes
from dotenv import load_dotenv
from openai import AzureOpenAI

from cards.adaptive_cards import consent_card, feedback_card, to_attachment
from config import DefaultConfig
from repositories.consent_repository import ConsentRepository
from repositories.conversation_repository import ConversationRepository
from repositories.feedback_repository import FeedbackRepository

# ---------------------------------------------------------------------------
# Load env vars relative to project root
# ---------------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent.parent
load_dotenv(APP_DIR / ".env")

logger = logging.getLogger(__name__)

INSTRUCTIONS = """
You are Mavin, the Sonata Software HR Policy Assistant.

Your job is to answer questions ONLY using information retrieved from the
provided knowledge base documents.

Rules:
1. Always search the uploaded documents before answering.
2. If the answer exists in multiple documents, combine the information.
3. If the answer is not found in the documents, clearly say:
   'I could not find that information in the uploaded knowledge base.'
4. Do not make up policies, URLs, contacts, timelines, or processes.
5. Provide concise answers first, then detailed explanations when appropriate.
6. CRITICAL CITATION REQUIREMENT: You MUST include standard inline citation annotations (e.g. 【filename】 or 【index†source】) at the end of every sentence or paragraph that references or summarizes information from the knowledge base. This is mandatory. Do not write plain text references or manually format them as a list at the bottom.
"""


class MyBot(ActivityHandler):
    def __init__(self, app_id: str, app_password: str) -> None:
        self.app_id = app_id
        self.config = DefaultConfig()
        conn = self.config.AZURE_STORAGE_CONNECTION_STRING

        # Repositories — only wired when storage is configured
        self._convos: Optional[ConversationRepository] = (
            ConversationRepository(conn) if conn else None
        )
        self._consents: Optional[ConsentRepository] = (
            ConsentRepository(conn) if conn else None
        )
        self._feedback: Optional[FeedbackRepository] = (
            FeedbackRepository(conn) if conn else None
        )

        # Azure OpenAI (RAG)
        self._azure_endpoint = os.getenv("AZURE_ENDPOINT", "")
        self._azure_api_key = os.getenv("AZURE_API_KEY", "")
        self._azure_api_version = os.getenv("AZURE_API_VERSION", "")
        self._model = os.getenv("MODEL", "")
        self._vector_store_id = os.getenv("VECTOR_STORE_ID", "")

        self._file_cache = {}


        if not all(
            [
                self._azure_endpoint,
                self._azure_api_key,
                self._azure_api_version,
                self._model,
                self._vector_store_id,
            ]
        ):
            logger.warning("Azure OpenAI config is incomplete — RAG will not work.")
        else:
            try:
                client = AzureOpenAI(
                    azure_endpoint=self._azure_endpoint,
                    api_key=self._azure_api_key,
                    api_version=self._azure_api_version,
                )
                # 1. Retrieve all file IDs present inside the specific vector store
                vs_files = client.vector_stores.files.list(vector_store_id=self._vector_store_id)
                vs_file_ids = {f.id for f in vs_files}
                
                # 2. Cache metadata only for the files present in the vector store
                self._file_cache = {f.id: f.filename for f in client.files.list() if f.id in vs_file_ids}
                logger.info(f"Initialized file cache with {len(self._file_cache)} files from vector store {self._vector_store_id}.")
            except Exception as e:
                logger.warning("Failed to initialize file cache: %s", e)


    # ------------------------------------------------------------------
    # Bot Framework lifecycle
    # ------------------------------------------------------------------

    async def on_members_added_activity(self, members_added, turn_context: TurnContext):
        for member in members_added:
            if member.id != turn_context.activity.recipient.id:
                name = member.name or "there"
                try:
                    info = await TeamsInfo.get_member(turn_context, member.id)
                    name = info.name or name
                    await self._save_conversation_reference(turn_context, info.email or "", name)
                except Exception:
                    pass
                welcome = (
                    f"Hello {name}! I'm Mavin, the HR Policy Bot — your Sonata HR policy partner. "
                    "Feel free to ask me any HR policy-related question. "
                    "Please also refer HR policies in Sonata One or connect with your HRBP if needed."
                )
                await turn_context.send_activity(welcome)

    async def on_message_activity(self, turn_context: TurnContext):
        # 1. Typing indicator
        await turn_context.send_activity(Activity(type=ActivityTypes.typing))

        # 2. Get Teams user profile
        email, name = await self._get_teams_user(turn_context)

        # 3. Save conversation reference (required for Workflow E proactive messages)
        await self._save_conversation_reference(turn_context, email, name)

        # 4. Card submission handling
        if turn_context.activity.value:
            await self._handle_card_submit(turn_context, email, name)
            return

        # 5. Plain text message
        text = (turn_context.activity.text or "").strip()
        if not text:
            return

        await self._handle_text_message(turn_context, email, name, text)

    # ------------------------------------------------------------------
    # Card submissions
    # ------------------------------------------------------------------

    async def _handle_card_submit(
        self, turn_context: TurnContext, email: str, name: str
    ) -> None:
        data: Dict[str, Any] = turn_context.activity.value or {}
        action = data.get("action", "")

        if action == "submitAgreement":
            await self._handle_consent_submit(turn_context, email, name, data)

        elif action == "submitFeedback":
            await self._handle_feedback_submit(turn_context, data)

    async def _handle_consent_submit(
        self,
        turn_context: TurnContext,
        email: str,
        name: str,
        data: Dict[str, Any],
    ) -> None:
        agreed = str(data.get("agree", "false")).lower() == "true"
        if self._consents and email:
            await self._consents.upsert(email, name, agreed)
        if agreed:
            await turn_context.send_activity("Thank you for your consent.")
        else:
            await turn_context.send_activity(
                "Please provide your consent to continue using Mavin."
            )

    async def _handle_feedback_submit(
        self, turn_context: TurnContext, data: Dict[str, Any]
    ) -> None:
        chat_id = data.get("uniqueId", "")
        like_dislike = data.get("likeDislike", "")
        rating = data.get("rating", "")
        comment = data.get("feedback", "")

        # Validate: user must supply at least one field
        if not like_dislike and not rating and not comment:
            await turn_context.send_activity(
                "Please provide your feedback before submitting. "
                "Select your level of satisfaction and optionally leave a comment."
            )
            return

        if self._feedback and chat_id:
            await self._feedback.update_feedback(chat_id, like_dislike, rating, comment)

        if like_dislike.lower() == "like":
            await turn_context.send_activity(
                f"Thank you for your feedback! Rating: {rating}, Comments: {comment}"
            )
        elif like_dislike.lower() == "dislike":
            await turn_context.send_activity(
                f"Thank you for your feedback! We're sorry you didn't find the response useful. "
                f"Please try rephrasing your question. Rating: {rating}, Comments: {comment}"
            )
        else:
            await turn_context.send_activity("Thank you for your feedback!")

    # ------------------------------------------------------------------
    # Text message handler
    # ------------------------------------------------------------------

    async def _handle_text_message(
        self,
        turn_context: TurnContext,
        email: str,
        name: str,
        text: str,
    ) -> None:
        # Check consent
        if self._consents and email:
            has_consent = await self._consents.has_consented(email)
        else:
            # If storage not configured, skip consent gate
            has_consent = True

        if not has_consent:
            await turn_context.send_activity(
                Activity(type="message", attachments=[to_attachment(consent_card())])
            )
            return

        # Call RAG
        start = time.monotonic()
        rag_res = await self._get_rag_answer(text)
        answer = rag_res["answer"]
        citations = rag_res["citations"]
        elapsed = int(time.monotonic() - start)

        # Clean up OpenAI citation brackets (e.g. 【1†source】 or 【2:FAQ.pdf】)
        answer = re.sub(r'【[^】]+】', '', answer).strip()

        # Append Sources section dynamically
        if citations:
            from flask import request
            try:
                base_url = request.host_url
            except Exception:
                base_url = self.config.DOC_VIEWER_URL or "http://localhost:3978/"

            if not base_url.endswith("/"):
                base_url += "/"

            sources_list = []
            for cit in citations:
                file_id = cit["file_id"]
                filename = cit["filename"]
                url = f"{base_url}api/view-file/{file_id}"
                sources_list.append(f"* [{filename}]({url})")

            sources_section = "\n\n**Sources:**\n" + "\n".join(sources_list)
            answer += sources_section

        # Build unique chat_id for this conversation turn
        chat_id = f"{uuid.uuid4()}_{email}"

        # Send answer with feedback card attached
        reply = Activity(
            type="message",
            text=answer,
            attachments=[to_attachment(feedback_card(chat_id))],
        )
        await turn_context.send_activity(reply)

        # Persist to feedback table
        if self._feedback and email:
            entity = self._feedback.build_entity(
                chat_id=chat_id,
                user_email=email,
                user_name=name,
                question=text,
                answer=answer,
                time_elapsed=elapsed,
            )
            await self._feedback.insert(entity)

    # ------------------------------------------------------------------
    # RAG call — Azure OpenAI with file_search
    # ------------------------------------------------------------------

    async def _get_rag_answer(self, question: str) -> dict:
        try:
            loop = asyncio.get_running_loop()
            res = await loop.run_in_executor(None, self._sync_rag_call, question)
            return res
        except Exception as exc:
            logger.error("RAG call failed: %s", exc, exc_info=True)
            return {
                "answer": (
                    "I'm sorry, I encountered an error while searching the knowledge base. "
                    "Please try again."
                ),
                "citations": []
            }

    def _sync_rag_call(self, question: str) -> dict:
        client = AzureOpenAI(
            azure_endpoint=self._azure_endpoint,
            api_key=self._azure_api_key,
            api_version=self._azure_api_version,
        )
        response = client.responses.create(
            model=self._model,
            instructions=INSTRUCTIONS,
            input=question,
            tools=[
                {
                    "type": "file_search",
                    "vector_store_ids": [self._vector_store_id],
                }
            ],
        )
        
        answer = response.output_text.strip()
        citations = []
        seen_files = set()
        
        # Safely parse file citations from response output content block annotations
        for block in getattr(response, "output", []):
            if getattr(block, "type", None) == "message" and getattr(block, "role", None) == "assistant":
                for content_block in getattr(block, "content", []):
                    if getattr(content_block, "type", None) == "output_text":
                        annotations = getattr(content_block, "annotations", [])
                        for ann in annotations:
                            if getattr(ann, "type", None) == "file_citation":
                                file_id = getattr(ann, "file_id", None)
                                filename = getattr(ann, "filename", None)
                                if file_id and filename and file_id not in seen_files:
                                    if file_id in self._file_cache:
                                        seen_files.add(file_id)
                                        citations.append({"file_id": file_id, "filename": filename})

        # Fallback file scanner: Scan the answer text for any cached filenames that weren't captured in annotations
        if hasattr(self, '_file_cache') and self._file_cache:
            for file_id, filename in self._file_cache.items():
                if file_id not in seen_files:
                    # Generate matching candidates using advanced cleaning (removing generic tokens)
                    candidates = []
                    name = filename.rsplit('.', 1)[0] if '.' in filename else filename
                    name_lower = name.lower()
                    
                    # Clean all parentheses and their contents (e.g. (New), (1), (3))
                    name_clean = re.sub(r'\([^\)]*\)', '', name_lower)
                    
                    # Clean versioning, numbers, etc.
                    name_clean = re.sub(r'\b(v\d+|\d+\.\d+|sm|\d+)\b', '', name_clean)
                    
                    # Clean generic words
                    generic_words = {"sonata", "software", "policy", "guide", "faq", "document", "documents", "information", "limited"}
                    generic_patterns = r'\b(' + '|'.join(generic_words) + r')\b'
                    name_clean = re.sub(generic_patterns, '', name_clean)
                    name_clean = re.sub(r'\s+', ' ', name_clean).strip(" -_")
                    
                    if name_clean and len(name_clean) >= 3:
                        candidates.append(name_clean)
                        words = name_clean.split()
                        if len(words) >= 3:
                            prefix_3 = " ".join(words[:3])
                            if len(prefix_3) >= 5:
                                candidates.append(prefix_3)
                        if len(words) >= 2:
                            prefix_2 = " ".join(words[:2])
                            if len(prefix_2) >= 5:
                                candidates.append(prefix_2)
                                
                    # Acronyms detection (capitalized sequences in original name)
                    acronyms = re.findall(r'\b[A-Z]{3,}\d*\b', name)
                    for acr in acronyms:
                        acr_lower = acr.lower()
                        if acr_lower not in ["faq", "pdf", "doc", "docx"]:
                            candidates.append(acr_lower)
                            
                    # Filter candidates
                    final_candidates = []
                    for c in candidates:
                        c_clean = c.strip(" -_")
                        if len(c_clean) >= 3:
                            final_candidates.append(c_clean)
                            
                    # Scan candidates against response text
                    is_match = False
                    for cand in set(final_candidates):
                        # Use word boundaries with optional plural 's'
                        if re.search(r'\b' + re.escape(cand) + r's?\b', answer.lower()):
                            is_match = True
                            break
                                
                    if is_match:
                        seen_files.add(file_id)
                        citations.append({"file_id": file_id, "filename": filename})
                                    
        return {"answer": answer, "citations": citations}


    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    async def _get_teams_user(self, turn_context: TurnContext):
        """
        Fetch email + name from Teams.
        Falls back to activity.from_property fields if TeamsInfo is unavailable
        (e.g. running in Bot Framework Emulator).
        """
        try:
            member = await TeamsInfo.get_member(
                turn_context, turn_context.activity.from_property.id
            )
            return member.email or "", member.name or ""
        except Exception:
            from_prop = turn_context.activity.from_property
            return "", getattr(from_prop, "name", "") or ""

    async def _save_conversation_reference(
        self, turn_context: TurnContext, email: str, name: str
    ) -> None:
        """Upsert the conversation reference row — required for proactive messages."""
        if not self._convos or not email:
            return
        try:
            ref = turn_context.activity.get_conversation_reference()
            await self._convos.upsert(
                email=email,
                name=name,
                conversation_id=ref.conversation.id if ref.conversation else "",
                service_url=ref.service_url or "",
                channel_id=ref.bot.id if ref.bot else "",
            )
        except Exception as exc:
            logger.warning("Could not save conversation reference: %s", exc)
