import asyncio
import time
import uuid
import math
from dataclasses import dataclass, field
from typing import Optional, List, TypeVar, Generic

from data.table_repository import TableRepository
from models.survey_data import SurveyData
from models.survey_trigger_config import SurveyTriggerConfig
from models.survey_user_response import SurveyResponse, AggregatedSurveyResponse, SurveyQuestionResponse
from models.employee_data import EmployeeData
from data.paged_result import PagedResult

T = TypeVar("T")


class SurveyService:
    def __init__(self, connection_string: str):
        self._survey_repo = TableRepository(SurveyData, connection_string)
        self._survey_config_repo = TableRepository(SurveyTriggerConfig, connection_string)
        self._survey_response_repo = TableRepository(SurveyResponse, connection_string)
        self._employee_repo = TableRepository(EmployeeData, connection_string)

    async def get_survey_by_id_and_category(self, index: int, category: str) -> Optional[SurveyData]:
        surveys = await self._survey_repo.get_all()
        return next((x for x in surveys if x.ID == index and x.Category == category), None)

    async def get_total_count_async(self, category: str) -> int:
        surveys = await self._survey_repo.get_all()
        return sum(1 for x in surveys if x.Category == category)

    async def get_survey_trigger_configs(self) -> List[SurveyTriggerConfig]:
        return await self._survey_config_repo.get_all()

    async def fetch_all_user_responses(self, category: str) -> List[SurveyResponse]:
        responses = await self._survey_response_repo.get_all()
        return [x for x in responses if x.SurveyCategory == category]

    async def get_all_survey_questions(self) -> List[SurveyData]:
        return await self._survey_repo.get_all()

    async def create_or_update_survey(self, data: SurveyData) -> bool:
        try:
            surveys = await self._survey_repo.get_all()
            record = next((x for x in surveys if x.ID == data.ID and x.Category == data.Category), None)

            if record is None:
                survey_data = SurveyData()
                survey_data.Question = data.Question
                survey_data.ID = data.ID
                survey_data.Category = data.Category
                survey_data.QuestionType = data.QuestionType
                survey_data.card_type = data.card_type
                survey_data.ScaleID = data.ScaleID
                await self._survey_repo.upsert(survey_data.to_entity())
            else:
                record.Question = data.Question
                await self._survey_repo.upsert(record.to_entity())

            return True
        except Exception as ex:
            print(f"Error in create_or_update_survey: {ex}")
            return False

    async def create_or_update_survey_trigger_config(self, data: SurveyTriggerConfig) -> bool:
        try:
            configs = await self._survey_config_repo.get_all()
            existing_record = next((x for x in configs if x.Id == data.Id), None)

            if existing_record is None:
                new_config = SurveyTriggerConfig()
                new_config.Id = str(uuid.uuid4())
                new_config.SurveyCategory = data.SurveyCategory
                new_config.DaysAfterJoining = data.DaysAfterJoining
                new_config.trigger_type = data.trigger_type
                new_config.WelcomeMessage = data.WelcomeMessage
                await self._survey_config_repo.upsert(new_config.to_entity())
            else:
                existing_record.DaysAfterJoining = data.DaysAfterJoining
                existing_record.trigger_type = data.trigger_type
                await self._survey_config_repo.upsert(existing_record.to_entity())

            return True
        except Exception as ex:
            print(f"Error in create_or_update_survey_trigger_config: {ex}")
            return False

    async def get_all_survey_trigger_configs(self) -> List[SurveyTriggerConfig]:
        return await self._survey_config_repo.get_all()

    async def fetch_and_aggregate_survey_responses(self, category: str) -> List[AggregatedSurveyResponse]:
        start_time = time.time()
        try:
            # Fetch survey and employee data
            all_responses = await self._survey_response_repo.get_all()
            survey_responses = [x for x in all_responses if x.SurveyCategory == category]
            employee_data = await self._employee_repo.get_all()
            survey = await self._survey_repo.get_all()

            # Group responses by EmployeeEmail
            grouped: dict[str, List[SurveyResponse]] = {}
            for response in survey_responses:
                grouped.setdefault(response.EmployeeEmail, []).append(response)

            aggregated_responses = []
            for email, group in grouped.items():
                sid1 = [r for r in group if r.SurveyId == 1]
                last_submission_date = max((r.SubmissionDate for r in sid1), default="")
                last_submission_time = max((r.SubmissionTime for r in sid1), default="")
                first_response = group[0]

                emp = next(
                    (e for e in employee_data if e.EmployeeEmail.lower() == first_response.EmployeeEmail.lower()),
                    None
                )
                if emp is None:
                    print(f"No employee data found for email: {first_response.EmployeeEmail}")

                responses = []
                for response in sorted(group, key=lambda r: r.SurveyId):
                    question = next(
                        (x for x in survey if x.Category == category and x.ID == response.SurveyId),
                        None
                    )
                    responses.append(SurveyQuestionResponse(
                        Question=question.Question if question else "Unknown",
                        Response=response.UserResponse
                    ))

                aggregated_responses.append(AggregatedSurveyResponse(
                    EmployeeName=first_response.EmployeeName or "Unknown",
                    EmployeeEmail=first_response.EmployeeEmail or "Unknown",
                    EmployeeLocation=emp.EmployeeLocation if emp else "Unknown",
                    Band=emp.Grade if emp else "Unknown",
                    SurveyCategory=first_response.SurveyCategory,
                    Department=emp.FunctionalArea if emp else "Unknown",
                    SubmissionDate=last_submission_date,
                    EmployeeType=emp.EmployeeType if emp else "Unknown",
                    DateOfJoining=emp.EmployeeDOJ if emp else "Unknown",
                    EmployeeId=emp.EmployeeId if emp else "Unknown",
                    GroupCompany=emp.GroupCompany if emp else "Unknown",
                    Responses=responses,
                    SubmissionTime=last_submission_time,
                ))

            return aggregated_responses

        finally:
            elapsed = (time.time() - start_time) * 1000
            print(f"fetch_and_aggregate_survey_responses executed in {elapsed:.2f} ms for category: {category}")

    async def fetch_and_aggregate_survey_responses_paged(
        self,
        category: str,
        page: int,
        page_size: int
    ) -> PagedResult[AggregatedSurveyResponse]:

        all_survey_responses = [
            x for x in await self._survey_response_repo.get_all()
            if x.SurveyCategory == category
        ]

        total_records = len(all_survey_responses)
        total_pages = math.ceil(total_records / page_size)

        # Apply pagination — equivalent to .Skip().Take()
        paged_responses = all_survey_responses[(page - 1) * page_size: page * page_size]

        employee_data = await self._employee_repo.get_all()

        # Group by EmployeeEmail
        grouped: dict[str, List[SurveyResponse]] = {}
        for response in paged_responses:
            grouped.setdefault(response.EmployeeEmail, []).append(response)

        # Equivalent to Task.WhenAll — run all group aggregations concurrently
        async def build_aggregated(group: List[SurveyResponse]) -> AggregatedSurveyResponse:
            sid1 = [r for r in group if r.SurveyId == 1]
            last_submission_date = max((r.SubmissionDate for r in sid1), default="")
            last_submission_time = max((r.SubmissionTime for r in sid1), default="")
            first_response = group[0]

            emp = next(
                (e for e in employee_data if e.EmployeeEmail.lower() == first_response.EmployeeEmail.lower()),
                None
            )

            responses = []
            for response in sorted(group, key=lambda r: r.SurveyId):
                question = await self._get_survey_question_by_id(response.SurveyId, category)
                responses.append(SurveyQuestionResponse(
                    Question=question or "Unknown",
                    Response=response.UserResponse
                ))

            return AggregatedSurveyResponse(
                EmployeeName=emp.EmployeeName if emp else "Unknown",
                EmployeeEmail=emp.EmployeeEmail if emp else "Unknown",
                EmployeeLocation=emp.EmployeeLocation if emp else "Unknown",
                Band=emp.Grade if emp else "Unknown",
                SurveyCategory=first_response.SurveyCategory,
                Department=emp.FunctionalArea if emp else "Unknown",
                SubmissionDate=last_submission_date,
                EmployeeType=emp.EmployeeType if emp else "Unknown",
                DateOfJoining=emp.EmployeeDOJ if emp else "Unknown",
                EmployeeId=emp.EmployeeId if emp else "Unknown",
                GroupCompany=emp.GroupCompany if emp else "Unknown",
                Responses=responses,
                SubmissionTime=last_submission_time,
            )

        tasks = [build_aggregated(group) for group in grouped.values()]
        aggregated_responses = await asyncio.gather(*tasks)

        return PagedResult(
            Data=list(aggregated_responses),
            TotalRecords=total_records,
            TotalPages=total_pages,
            CurrentPage=page,
            PageSize=page_size
        )

    async def _get_survey_question_by_id(self, id: int, category: str) -> Optional[str]:
        surveys = await self._survey_repo.get_all()
        survey = next((x for x in surveys if x.Category == category and x.ID == id), None)
        return survey.Question if survey else None