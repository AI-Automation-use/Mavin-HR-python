# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License.

import os
import json
import asyncio
import uuid
from typing import List
from botbuilder.core import CardFactory, TurnContext, MessageFactory, BotFrameworkAdapter
from botbuilder.core.teams import TeamsActivityHandler, TeamsInfo
from botbuilder.schema import CardAction, HeroCard, Mention, ConversationParameters, Attachment, Activity, ActivityTypes, ConversationReference, ChannelAccount, ConversationAccount
from botbuilder.schema.teams import TeamInfo, TeamsChannelAccount
from botbuilder.schema._connector_client_enums import ActionTypes
from config import DefaultConfig
from services.adaptive_card_generator import AdaptiveCardGenerator
from models.conversation_reference_items import ConversationReferenceItems, SurveyState
from data.table_repository import TableRepository
from services.survey_service import SurveyService
from services.employee_service import EmployeeService
from urllib.parse import quote
from models.mavin_feedback_and_requests import MavinFeedbackAndRequests
from models.concent import Consent
from botbuilder.integration.aiohttp import BotFrameworkHttpAdapter
from datetime import datetime
from models.proactive_message_activity_log import ProactiveMessageActivityLog

ADAPTIVECARDTEMPLATE = "resources/UserMentionCardTemplate.json"

class TeamsConversationBot(TeamsActivityHandler):
    conversation_references = {}

    def __init__(self, config: DefaultConfig, adapter: BotFrameworkHttpAdapter):
        self._app_id = config.APP_ID
        self._app_password = config.APP_PASSWORD
        self._config = config
        self._convo_repo=TableRepository(ConversationReferenceItems, config)
        self._employee_service = EmployeeService(config)
        self._survey_state_repo = TableRepository(SurveyState, config)
        self._repo_mavin_feedback = TableRepository(MavinFeedbackAndRequests, config)
        self._repo_concent = TableRepository(Consent, config)
        self._adapter = adapter

    async def on_teams_members_added(  # pylint: disable=unused-argument
        self,
        teams_members_added: list[TeamsChannelAccount],
        team_info: TeamInfo,
        turn_context: TurnContext,
    ):
        for member in teams_members_added:
            if member.id != turn_context.activity.recipient.id:
                await turn_context.send_activity(
                    f"Welcome to the team { member.given_name } { member.surname }. "
                )

    async def on_message_activity(self, turn_context: TurnContext):
        await turn_context.send_activity(Activity(type=ActivityTypes.typing))

        #member = await TeamsInfo.get_member(turn_context, turn_context.activity.from_property.id)

        email = "shreyas.hr@sonata-software.com" #member.email
        user_name = "Shreyas" #member.name
        adaptive_card_generator = AdaptiveCardGenerator(self._config)
        reference = turn_context.activity.get_conversation_reference()
        survey_service = SurveyService(self._config)

        try:
            items = ConversationReferenceItems()
            items.conversation_id = reference.conversation.id
            items.channel_id = reference.bot.id
            items.user_email = email
            items.conversation_url = reference.service_url
            items.user_name = user_name
            await self.create_or_update_conversation_items(items)


        except:
            pass

        emp_data = await self._employee_service.get_employee_data_by_mail(email)
        survey_states = [x for x in await self._survey_state_repo.get_all() if x.UserEmail.lower() == email.lower()]

        if turn_context.activity.text:
            if len(survey_states) > 0:
                for survey_state in survey_states:
                    total_questions = await survey_service.get_total_count_async(survey_state.SurveyCategory)
                    resending_survey_question = await survey_service.get_survey_by_id_and_category(survey_state.CurrentSurveyIndex, survey_state.SurveyCategory)
                    max_question_reached = survey_state.CurrentSurveyIndex >= total_questions

                    if survey_state.CurrentSurveyIndex < total_questions:
                        next_question = f"Q({survey_state.CurrentSurveyIndex}/{total_questions}). {resending_survey_question.Question}"
                        current_survey_index = survey_state.CurrentSurveyIndex
                        reminder_message = f"Hey **{user_name}**, you haven't completed {survey_state.SurveyCategory} survey yet. You are currently at question {current_survey_index} out of {total_questions}. Please complete the survey. Continue survey from here."
                        adaptive_card = await adaptive_card_generator.create_survey_card_async(
                            next_question,
                            resending_survey_question.QuestionType,
                            current_survey_index,
                            reference.conversation.id,
                            email,
                            survey_state.SurveyCategory,
                            str(resending_survey_question.CardType),
                            max_question_reached,
                            resending_survey_question.ScaleID
                        )
                        await turn_context.send_activity(MessageFactory.text(reminder_message))
                        await turn_context.send_activity(MessageFactory.attachment(adaptive_card))
                        return
                    
            text = turn_context.activity.text or ""

            keywords = ["recon", "carry forward", "leave balance"]

            contains_keywords = any(k.lower() in text.lower() for k in keywords)

            if contains_keywords:
                leavedata = await self._employee_service.get_leave_balance(email)

                message = f"Dear **{user_name}**,\r\n \r\n Please find your leave balance details as of Dec 2025 \r\n \r\n Policy: **{leavedata.Policy}**, \r\n \r\n Frozen Leaves: **{leavedata.FrozenLeaves}**, \r\n \r\n Closing Basket Leave Balance: **{leavedata.ClosingBasketLeaveBalance}**, \r\n \r\n Basket Leave Credit: **{leavedata.BasketLeaveCredit}**, \r\n \r\n Basket Leave Utilised: **{leavedata.BasketLeaveUtilised}**,\r\n \r\n Carry Forward Basket Leave Balance: **{leavedata.CarryForwardBasketLeaveBalance}**, \r\n \r\n Closing Sick Leave Balance: **{leavedata.ClosingSickLeaveBalance}**, \r\n \r\n Sick Leave Credit: **{leavedata.SickLeaveCredit}**, \r\n \r\n Sick Leave Utilised: **{leavedata.SickLeaveUtilised}**, \r\n \r\n Carry Forward Sick Leave Balance: **{leavedata.CarryForwardSickLeaveBalance}** \r\n \r\n \r\n \r\n [Sonata Software Limited - India Leaves Policy (New).docx]({self._config.DOC_VIEWER_URL + quote("https://sonatahrstorage.blob.core.windows.net/sonata-gpt/apps_1e7eed05-a389-437d-9cd2-a5b7dcb6439b/43d83516-63ec-4d61-9e6e-c2c2e767dd9e?sv=2021-12-02&se=2031-02-27T12%3A10%3A03Z&sr=b&sp=r&sig=Zl1w2OJOduLDL%2BJIhI7hqbBlA2WBih7JeXSdMiLqZEI%3D")}) \r\n \r\n [Sonata Software Limited - India Leaves Policy (Old).docx]({self._config.DOC_VIEWER_URL + quote("https://sonatahrstorage.blob.core.windows.net/sonata-gpt/apps_1e7eed05-a389-437d-9cd2-a5b7dcb6439b/47121cbe-0102-48c2-a29f-845a1c2c78b4?sv=2021-12-02&se=2031-02-27T12%3A10%3A03Z&sr=b&sp=r&sig=rPj2deDLebbqer3lDeACOJhMokQj9jnb1qUF8jOyb8g%3D")})"

                await turn_context.send_activity(MessageFactory.text(message))
                return

            if emp_data is not None and emp_data.EmployeeLocation != "India" and emp_data.EmployeeLocation != "United States":
                await turn_context.send_activity(
                    MessageFactory.text(
                        "Thank you!\n\nWe are currently in the process of upgrading Mavin for your region. For any further queries, please reach out to your HRBP"
                    ),
                )
                return

        if turn_context.activity.value is not None:
            submitted_data = turn_context.activity.value  # Python dict (no JObject needed)
            
            if submitted_data.get("action") is not None and (submitted_data.get("action") == "submitFeedback" or submitted_data.get("action") == "submitAgreement"):
                submit_action_data = turn_context.activity.value
                if submit_action_data is not None:
                    action = submit_action_data.get("action", "")
                    
                    if action == "submitFeedback":
                        feedback_type = submit_action_data.get("likeDislike", "")
                        rating = submit_action_data.get("rating", "")
                        feedback = submit_action_data.get("feedback", "")
                        unique_id = submit_action_data.get("uniqueId", "")
                        
                        entities = await self._repo_mavin_feedback.get_async(unique_id)
                        if entities is not None:
                            for entity in entities:
                                entity.custom_comment = feedback
                                if rating:  # Equivalent to !string.IsNullOrEmpty
                                    entity.rating = rating
                                entity.liked_or_disliked = feedback_type
                                await self._repo_mavin_feedback.upsert_async(entity)
                        else:
                            print("There is an error")
                        
                        if feedback_type.lower() == "like":
                            await turn_context.send_activity(
                                MessageFactory.text(f"Thank you for your feedback!\n Rating: {rating},\n Comments: {feedback}")
                            )
                        elif feedback_type.lower() == "dislike":
                            await turn_context.send_activity(
                                MessageFactory.text(
                                    f"Thank you for your feedback! We're sorry that you didn't find the"
                                    f" response useful, please try rephrasing the question and try again.\n Rating: {rating},\n Comments: {feedback}"
                                )
                            )
                        elif not feedback_type and not rating and not feedback:
                            await turn_context.send_activity(
                                MessageFactory.text(
                                    "Please provide your feedback before submitting. Your input is valuable to us and helps improve our service. Make sure "
                                    "to select your level of satisfaction and leave any comments or suggestions you might have. "
                                    "Thank you for your cooperation!"
                                )
                            )
                    
                    elif action == "submitAgreement":
                        concent = submit_action_data.get("agree", "false")
                        
                        entities_1 = await self._repo_concent.get_async(email)
                        if len(entities_1) > 0:
                            entities_1[0].concent = concent
                            await self._repo_concent.upsert_async(entities_1[0])
                        else:
                            consent_obj = Consent(email)
                            consent_obj.username = user_name
                            consent_obj.concent = concent
                            await self._repo_concent.upsert_async(consent_obj)
                        
                        if concent == "true":
                            await turn_context.send_activity(
                                MessageFactory.text("Thank you for your consent")
                            )
                        else:
                            await turn_context.send_activity(
                                MessageFactory.text("Please provide your consent to continue using Mavin")
                            )

            elif submitted_data.get("action") is not None and submitted_data.get("action") == "surveysubmit":
    # Process survey in background to prevent "Something went wrong" error
                async def background_survey_processing():
                    try:
                        # Small delay to ensure HTTP response is sent first
                        await asyncio.sleep(0.3)  # 300ms
                        
                        # Continue conversation proactively using your existing pattern
                        async def survey_callback(proactive_context, ct):
                            # Call your existing handle_survey_submit method
                            await self.handle_survey_submit(proactive_context, submitted_data, email, user_name, reference, ct)
                        
                        await self._adapter.continue_conversation(
                            self._app_id,
                            reference,
                            survey_callback,
                            None  # CancellationToken equivalent
                        )
                    except Exception as ex:
                        print(f"Background survey processing error: {str(ex)}")
                        import traceback
                        print(f"Stack trace: {traceback.format_exc()}")
                        
                        # Send error message to user
                        try:
                            async def error_callback(error_context, ct):
                                await error_context.send_activity(
                                    MessageFactory.text("Sorry, there was an error processing your survey response. Please try again."),
                                    ct
                                )
                            
                            await self._adapter.continue_conversation(
                                self._app_id,
                                reference,
                                error_callback,
                                None
                            )
                        except Exception as inner_ex:
                            print(f"Error sending error message: {str(inner_ex)}")
                
                # Fire and forget - run in background
                asyncio.create_task(background_survey_processing())
                
                # CRITICAL: Return immediately so HTTP 200 is sent right away
                return


        #---------------------------------------------------------------
        await asyncio.sleep(60)

        TurnContext.remove_recipient_mention(turn_context.activity)
        text = turn_context.activity.text.strip().lower()

        if "mention me" in text:
            await self._mention_adaptive_card_activity(turn_context)
            return

        if "mention" in text:
            await self._mention_activity(turn_context)
            return

        if "update" in text:
            await self._send_card(turn_context, True)
            return

        if "message" in text:
            # Save the conversation reference for proactive messaging
            conversation_reference = TurnContext.get_conversation_reference(turn_context.activity)
            user_id = turn_context.activity.from_property.id
            TeamsConversationBot.conversation_references[user_id] = conversation_reference

            await self._message_all_members(turn_context)
            return

        if "who" in text:
            await self._get_member(turn_context)
            return

        if "delete" in text:
            await self._delete_card_activity(turn_context)
            return

        await self._send_card(turn_context, False)
        return
    
    async def handle_survey_submit(
    self,
    turn_context,
    submitted_data: dict,
    email: str,
    username: str,
    reference,
    cancellation_token
):
        """
        Handle survey submission.
        
        Args:
            turn_context: Turn context
            submitted_data: Submitted survey data
            email: User email
            username: User name
            reference: Conversation reference
            cancellation_token: Cancellation token
        """
        adaptive_card_generator = AdaptiveCardGenerator(self._configuration)
        
        # Get user rating with fallback chain
        user_rating = (
            submitted_data.get("response") or 
            submitted_data.get("rating") or 
            ""
        )
        
        survey_id = int(submitted_data.get("surveyId", 0))
        survey_type = submitted_data.get("surveyType", "")
        survey_category = submitted_data.get("category", "")
        survey_service = SurveyService(self._configuration)
        
        reasons = None
        
        # Check if reasons exists and is a string
        if "reasons" in submitted_data:
            reasons_value = submitted_data.get("reasons")
            if isinstance(reasons_value, str):
                reasons = reasons_value.strip()
        
        # Append reasons to user rating if present
        if reasons and reasons.strip():
            user_rating += ", " + reasons
        
        total_questions = await survey_service.get_total_count_async(survey_category)
        
        # Get survey state
        all_states = await self._survey_state_repo.get_async()
        survey_state = next(
            (x for x in all_states 
            if x.user_email.lower() == email.lower() and x.survey_category == survey_category),
            None
        )
        
        if survey_state is None:
            await turn_context.send_activity(
                MessageFactory.text("Error: Survey state not found."),
                cancellation_token
            )
            return
        
        current_survey_index = survey_state.current_survey_index
        
        await self.create_or_update_survey_response(
            email, survey_type, username, survey_id, user_rating, survey_category
        )
        
        if survey_id == current_survey_index:
            current_survey_index += 1
            max_question_reached = current_survey_index >= total_questions
            
            next_survey_question = await survey_service.get_survey_by_id_and_category(
                current_survey_index, survey_category
            )
            
            if next_survey_question is not None:
                current_index = survey_state.current_survey_index
                remaining_questions = total_questions - survey_state.current_survey_index
                
                if remaining_questions == 1:
                    progress_message = "Almost there, just one more question to go! 👍"
                    await turn_context.send_activity(
                        MessageFactory.text(progress_message),
                        cancellation_token
                    )
                elif current_survey_index % 5 == 0:
                    progress_message = f"Great job! You've completed **{current_index}** out of **{total_questions}** questions."
                    await turn_context.send_activity(
                        MessageFactory.text(progress_message),
                        cancellation_token
                    )
                else:
                    progress_message = f"Thanks for submitting, You have completed {current_index} Questions out of {total_questions}! 👍"
                    await turn_context.send_activity(
                        MessageFactory.text(progress_message),
                        cancellation_token
                    )
                
                await self.create_or_update_survey_state(
                    email,
                    reference.conversation.id,
                    next_survey_question.question_type,
                    current_survey_index,
                    survey_category
                )
                
                next_question = f"Q({current_survey_index}/{total_questions}). {next_survey_question.question}"
                
                card = await adaptive_card_generator.create_survey_card_async(
                    next_question,
                    next_survey_question.question_type,
                    next_survey_question.id,
                    reference.conversation.id,
                    email,
                    survey_category,
                    str(next_survey_question.card_type),
                    max_question_reached,
                    next_survey_question.scale_id
                )
                
                await turn_context.send_activity(
                    MessageFactory.attachment(card),
                    cancellation_token
                )
            else:
                await turn_context.send_activity(
                    MessageFactory.text(f"Thank you **{username}** for completing the survey!!"),
                    cancellation_token
                )
        else:
            await turn_context.send_activity(
                MessageFactory.text(f"Thank you for resubmitting your response for question number {survey_id}. Your response has been updated."),
                cancellation_token
            )


    async def send_initial_survey(self, items, category: str):
        """
        Send initial survey to user.
        
        Args:
            items: ConversationReferenceItems object
            category: Survey category
        """
        new_reference = ConversationReference(
            bot=ChannelAccount(id=items.channel_id),
            conversation=ConversationAccount(id=items.conversation_id),
            service_url=items.conversation_url
        )
        
        try:
            async def survey_callback(turn_context, cancellation_token):
                survey_service = SurveyService(self._configuration)
                first_survey_question = await survey_service.get_survey_by_id_and_category(1, category)
                card_type = str(first_survey_question.card_type)
                total_questions = await survey_service.get_total_count_async(category)
                
                # Get welcome message
                all_configs = await survey_service.get_all_survey_trigger_configs()
                welcome_message = next(
                    (x.welcome_message for x in all_configs if x.survey_category == category),
                    None
                )
                
                if first_survey_question is not None:
                    first_question = f"Q(1/{total_questions}). {first_survey_question.question}"
                    welcome_message = f"Dear **{items.user_name}**,\n\n{welcome_message}"
                    
                    adaptive_card_json = AdaptiveCardGenerator(self._configuration)
                    current_survey_index = 1
                    convo_id = items.conversation_id
                    email = items.user_email
                    
                    await self.create_or_update_survey_state(
                        email,
                        convo_id,
                        first_survey_question.question_type,
                        current_survey_index,
                        category
                    )
                    
                    card = await adaptive_card_json.create_survey_card_async(
                        first_question,
                        first_survey_question.question_type,
                        first_survey_question.id,
                        convo_id,
                        email,
                        category,
                        card_type,
                        False,
                        first_survey_question.scale_id
                    )
                    
                    await turn_context.send_activity(welcome_message)
                    await turn_context.send_activity(
                        MessageFactory.attachment(card),
                        cancellation_token
                    )
                    
                    # Create log data
                    now = datetime.now()
                    log_data = ProactiveMessageActivityLog()
                    log_data.partition_key = items.conversation_id
                    log_data.row_key = items.conversation_id
                    log_data.activity_id = str(uuid.uuid4())
                    log_data.user_email = items.user_email
                    log_data.activity_type = category
                    log_data.is_delivered = True
                    log_data.submission_date = now.strftime("%m/%d/%Y")
                    log_data.submission_time = now.strftime("%H:%M:%S")
                    
                    await self._pro_message_log_repo.upsert_async(log_data)
            
            await self._adapter.continue_conversation(
                self._app_id,
                new_reference,
                survey_callback
            )
            
        except Exception as ex:
            print(str(ex))
    
    async def _create_or_update_conversation_items(self, items: ConversationReferenceItems) -> bool:
        records = await self._convo_repo.get_all()

        # Check if a record with the same username exists
        existing_record = next((r for r in records if r.UserEmail == items.UserEmail), None)

        if existing_record is not None:
            existing_record.ConversationId = items.ConversationId
            existing_record.ConversationUrl = items.ConversationUrl
            existing_record.ChannelId = items.ChannelId
            await self._convo_repo.upsert(existing_record.to_entity())
            return True
        else:
            new_record = ConversationReferenceItems()
            new_record.UserName = items.UserName
            new_record.ConversationId = items.ConversationId
            new_record.ConversationUrl = items.ConversationUrl
            new_record.UserEmail = items.UserEmail
            new_record.partition_key = f"Employee_{items.UserEmail}"
            new_record.row_key = new_record.partition_key
            await self._convo_repo.upsert(new_record.to_entity())
            return True

    async def _mention_adaptive_card_activity(self, turn_context: TurnContext):
        try:
            member = await TeamsInfo.get_member(
                turn_context, turn_context.activity.from_property.id
            )
        except Exception as e:
            if "MemberNotFoundInConversation" in e.args[0]:
                await turn_context.send_activity("Member not found.")
                return
            else:
                raise

        card_path = os.path.join(os.getcwd(), ADAPTIVECARDTEMPLATE)
        with open(card_path, "rb") as in_file:
            template_json = json.load(in_file)
        
        for t in template_json["body"]:
            t["text"] = t["text"].replace("${userName}", member.name)        
        for e in template_json["msteams"]["entities"]:
            e["text"] = e["text"].replace("${userName}", member.name)
            e["mentioned"]["id"] = e["mentioned"]["id"].replace("${userUPN}", member.user_principal_name)
            e["mentioned"]["id"] = e["mentioned"]["id"].replace("${userAAD}", member.aad_object_id)
            e["mentioned"]["name"] = e["mentioned"]["name"].replace("${userName}", member.name)
        
        adaptive_card_attachment = Activity(
            attachments=[CardFactory.adaptive_card(template_json)]
        )
        await turn_context.send_activity(adaptive_card_attachment)

    async def _mention_activity(self, turn_context: TurnContext):
        mention = Mention(
            mentioned=turn_context.activity.from_property,
            text=f"<at>{turn_context.activity.from_property.name}</at>",
            type="mention",
        )

        reply_activity = MessageFactory.text(f"Hello {mention.text}")
        reply_activity.entities = [Mention().deserialize(mention.serialize())]
        await turn_context.send_activity(reply_activity)

    async def _send_card(self, turn_context: TurnContext, isUpdate):
        buttons = [
            CardAction(
                type=ActionTypes.message_back,
                title="Message all members",
                text="messageallmembers",
            ),
            CardAction(type=ActionTypes.message_back, title="Who am I?", text="whoami"),
            CardAction(type=ActionTypes.message_back, title="Find me in Adaptive Card", text="mention me"),
            CardAction(
                type=ActionTypes.message_back, title="Delete card", text="deletecard"
            ),
        ]
        if isUpdate:
            await self._send_update_card(turn_context, buttons)
        else:
            await self._send_welcome_card(turn_context, buttons)

    async def _send_welcome_card(self, turn_context: TurnContext, buttons):
        buttons.append(
            CardAction(
                type=ActionTypes.message_back,
                title="Update Card",
                text="updatecardaction",
                value={"count": 0},
            )
        )
        card = HeroCard(
            title="Welcome Card", text="Click the buttons.", buttons=buttons
        )
        await turn_context.send_activity(
            MessageFactory.attachment(CardFactory.hero_card(card))
        )

    async def _send_update_card(self, turn_context: TurnContext, buttons):
        data = turn_context.activity.value
        data["count"] += 1
        buttons.append(
            CardAction(
                type=ActionTypes.message_back,
                title="Update Card",
                text="updatecardaction",
                value=data,
            )
        )
        card = HeroCard(
            title="Updated card", text=f"Update count {data['count']}", buttons=buttons
        )

        updated_activity = MessageFactory.attachment(CardFactory.hero_card(card))
        updated_activity.id = turn_context.activity.reply_to_id
        await turn_context.update_activity(updated_activity)

    async def _get_member(self, turn_context: TurnContext):
        try:
            member = await TeamsInfo.get_member(
                turn_context, turn_context.activity.from_property.id
            )
        except Exception as e:
            if "MemberNotFoundInConversation" in e.args[0]:
                await turn_context.send_activity("Member not found.")
            else:
                raise
        else:
            await turn_context.send_activity(f"You are: {member.name}")

    async def _message_all_members(self, turn_context: TurnContext):
        team_members = await self._get_paged_members(turn_context)

        for member in team_members:
            user_id = member.id
            conversation_reference = TeamsConversationBot.conversation_references.get(user_id)
            if conversation_reference:
                async def send_message(tc: TurnContext):
                    await tc.send_activity(f"Hello {member.name}. I'm a Teams conversation bot.")

                await turn_context.adapter.continue_conversation(
                    conversation_reference,
                    send_message,
                    self._app_id
                )

        await turn_context.send_activity(
            MessageFactory.text("All messages have been sent")
        )

    async def _get_paged_members(
        self, turn_context: TurnContext
    ) -> List[TeamsChannelAccount]:
        paged_members = []
        continuation_token = None

        while True:
            current_page = await TeamsInfo.get_paged_members(
                turn_context, continuation_token, 100
            )
            continuation_token = current_page.continuation_token
            paged_members.extend(current_page.members)

            if continuation_token is None:
                break

        return paged_members

    async def _delete_card_activity(self, turn_context: TurnContext):
        await turn_context.delete_activity(turn_context.activity.reply_to_id)
#---------------------------------------------------------------- added by me - start
  
