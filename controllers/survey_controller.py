import logging
from survey_service import SurveyService
from bots.teams_conversation_bot import TeamsConversationBot
from employee_service import EmployeeService
from botbuilder.integration.aiohttp import BotFrameworkHttpAdapter
from config import DefaultConfig

logger = logging.getLogger(__name__)


class SurveysController:
    """Controller for survey-related operations (business logic only)."""

    def __init__(self, configuration: DefaultConfig, adapter: BotFrameworkHttpAdapter):
        self._configuration = configuration
        self._survey_service = SurveyService(configuration)
        self._adapter = adapter
        self._bot = TeamsConversationBot(configuration, self._adapter)
        self._employee_service = EmployeeService(configuration)

    async def fetch_all_user_responses(self, category: str):
        try:
            return await self._survey_service.fetch_and_aggregate_survey_responses(category)
        except Exception as ex:
            logger.error(f"Error fetching responses for category: {category}", exc_info=True)
            raise

    async def get_all_survey_questions(self):
        try:
            return await self._survey_service.get_all_survey_questions()
        except Exception as ex:
            logger.error("Error fetching survey questions", exc_info=True)
            raise

    async def create_or_update_survey(self, data: dict):
        try:
            return await self._survey_service.create_or_update_survey(data)
        except Exception as ex:
            logger.error("Error creating or updating survey", exc_info=True)
            raise

    async def create_or_update_survey_trigger_config(self, data: dict):
        try:
            result = await self._survey_service.create_or_update_survey_trigger_config(data)
            return {"success": result}
        except Exception as ex:
            logger.error("Error creating/updating survey trigger config.", exc_info=True)
            raise

    async def get_all_survey_trigger_configs(self):
        try:
            return await self._survey_service.get_all_survey_trigger_configs()
        except Exception as ex:
            logger.error("Error fetching survey trigger configs", exc_info=True)
            raise

    async def trigger_survey(self, data: dict):
        try:
            email = data.get("Email")
            category = data.get("Category")

            emp_data = await self._employee_service.GetEmployeeDataByMail(email)
            emp_type = emp_data.EmployeeType

            if emp_type in ["Permanent", "Fixed Term Employee"]:
                matching_convo = await self._employee_service.GetConversationRefferenceByEmail(email)

                if matching_convo:
                    await self._bot.send_initial_survey(matching_convo, category)
                    return {"message": "Surveys triggered successfully."}

                logger.warning(f"No conversation reference found for email: {email}")
                return {"message": "No conversation reference found."}

            return {"message": "Employee type is not full time."}

        except Exception as ex:
            logger.error("Error triggering surveys.", exc_info=True)
            raise