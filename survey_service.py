import asyncio
import math
import time
import uuid
from typing import Generic, List, Optional, TypeVar
from data.table_repository import TableRepository
from models.survey_data import SurveyData
from models.survey_trigger_config import SurveyTriggerConfig
from models.survey_user_response import SurveyResponse
from models.employee_data import EmployeeData

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Stub repository – wire up to your actual Azure Table Storage client
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# SurveyService
# ---------------------------------------------------------------------------

class SurveyService:
    def __init__(self, configuration):
        self._configuration = configuration
        self._surveyRepo: TableRepository = TableRepository(SurveyData, configuration)
        self._surveyConfigRepo: TableRepository = TableRepository(SurveyTriggerConfig, configuration)
        self._surveyResponseRepo: TableRepository = TableRepository(SurveyResponse, configuration)
        self._employeeRepo: TableRepository = TableRepository(EmployeeData, configuration)

    async def GetSurveyByIdAndCategory(self, index: int, category: str):
        survey = next(
            (x for x in (await self._surveyRepo.GetAsync()) if x.ID == index and x.Category == category),
            None
        )
        return survey

    async def GetTotalCountAsync(self, category: str) -> int:
        return sum(1 for x in (await self._surveyRepo.GetAsync()) if x.Category == category)

    async def GetSurveyTriggerConfigs(self):
        return list(await self._surveyConfigRepo.GetAsync())

    async def FetchAllUserResponses(self, category: str):
        return [x for x in (await self._surveyResponseRepo.GetAsync()) if x.SurveyCategory == category]

    async def GetAllSurveyQuestions(self):
        return await self._surveyRepo.GetAsync()

    async def CreateOrUpdatSurvey(self, data) -> bool:  # note: typo kept from original
        try:
            record = next(
                (x for x in (await self._surveyRepo.GetAsync()) if x.ID == data.ID and x.Category == data.Category),
                None
            )
            if record is None:
                surveyData = type(data)()
                surveyData.Question = data.Question
                surveyData.ID = data.ID
                surveyData.Category = data.Category
                surveyData.QuestionType = data.QuestionType
                surveyData.CardType = data.CardType
                surveyData.ScaleID = data.ScaleID
                await self._surveyRepo.UpsertAsync(surveyData)
                return True
            else:
                record.Question = data.Question
                await self._surveyRepo.UpsertAsync(record)
                return True
        except Exception as ex:
            return False

    async def CreateOrUpdateSurveyTriggerConfig(self, data) -> bool:
        try:
            existingRecord = next(
                (x for x in (await self._surveyConfigRepo.GetAsync()) if x.Id == data.Id),
                None
            )

            if existingRecord is None:
                newSurveyTriggerConfig = type(data)()
                newSurveyTriggerConfig.Id = str(uuid.uuid4())
                newSurveyTriggerConfig.SurveyCategory = data.SurveyCategory
                newSurveyTriggerConfig.DaysAfterJoining = data.DaysAfterJoining
                newSurveyTriggerConfig.Type = data.Type
                newSurveyTriggerConfig.WelcomeMessage = data.WelcomeMessage
                await self._surveyConfigRepo.UpsertAsync(newSurveyTriggerConfig)
            else:
                existingRecord.DaysAfterJoining = data.DaysAfterJoining
                existingRecord.Type = data.Type
                await self._surveyConfigRepo.UpsertAsync(existingRecord)

            return True
        except Exception as ex:
            return False

    async def GetAllSurveyTriggerConfigs(self):
        return list(await self._surveyConfigRepo.GetAsync())

    async def FetchAndAggregateSurveyResponses(self, category: str, page: int = None, pageSize: int = None):
        if page is not None and pageSize is not None:
            return await self._FetchAndAggregateSurveyResponsesPaged(category, page, pageSize)
        else:
            return await self._FetchAndAggregateSurveyResponsesAll(category)

    async def _FetchAndAggregateSurveyResponsesAll(self, category: str):
        stopwatch_start = time.monotonic()

        try:
            surveyResponses = [x for x in (await self._surveyResponseRepo.GetAsync()) if x.SurveyCategory == category]
            employeeData = await self._employeeRepo.GetAsync()
            survey = await self._surveyRepo.GetAsync()

            # Group by EmployeeEmail
            groups = {}
            for response in surveyResponses:
                groups.setdefault(response.EmployeeEmail, []).append(response)

            async def select_group(group_items):
                survey_id_1 = [r for r in group_items if r.SurveyId == 1]
                lastSubmissionDateStr = max((r.SubmissionDate for r in survey_id_1), default=None)
                lastSubmissionTimeStr = max((r.SubmissionTime for r in survey_id_1), default=None)
                firstResponse = group_items[0]
                emp = next(
                    (e for e in employeeData if e.EmployeeEmail.lower() == firstResponse.EmployeeEmail.lower()),
                    None
                )
                if emp is None:
                    print(f"No employee data found for email: {firstResponse.EmployeeEmail}")

                responses = []
                for response in sorted(group_items, key=lambda r: r.SurveyId):
                    question = next(
                        (x for x in survey if x.Category == category and x.ID == response.SurveyId),
                        None
                    )
                    sqr = SurveyQuestionResponse()
                    sqr.Question = question.Question if question else "Unknown"
                    sqr.Response = response.UserResponse
                    responses.append(sqr)

                result = AggregatedSurveyResponse()
                result.EmployeeName = firstResponse.EmployeeName if firstResponse else "Unknown"
                result.EmployeeEmail = firstResponse.EmployeeEmail if firstResponse else "Unknown"
                result.EmployeeLocation = emp.EmployeeLocation if emp else "Unknown"
                result.Band = emp.Grade if emp else "Unknown"
                result.SurveyCategory = firstResponse.SurveyCategory
                result.Department = emp.FunctionalArea if emp else "Unknown"
                result.SubmissionDate = lastSubmissionDateStr
                result.EmployeeType = emp.EmployeeType if emp else "Unknown"
                result.DateOfJoining = emp.EmployeeDOJ if emp else "Unknown"
                result.EmployeeId = emp.EmployeeId if emp else "Unknown"
                result.GroupCompany = emp.GroupCompany if emp else "Unknown"
                result.Responses = responses
                result.SubmissionTime = lastSubmissionTimeStr
                return result

            # Mirrors C#'s .Select(async ...).Select(t => t.Result) — sequential, like the original
            aggregatedResponses = []
            for group_items in groups.values():
                aggregatedResponses.append(await select_group(group_items))

            return aggregatedResponses

        finally:
            elapsed_ms = (time.monotonic() - stopwatch_start) * 1000
            print(f"FetchAndAggregateSurveyResponses executed in {elapsed_ms:.0f} ms for category: {category}")

    async def _FetchAndAggregateSurveyResponsesPaged(self, category: str, page: int, pageSize: int):
        allSurveyResponses = [x for x in (await self._surveyResponseRepo.GetAsync()) if x.SurveyCategory == category]

        totalRecords = len(allSurveyResponses)
        totalPages = math.ceil(totalRecords / pageSize)

        pagedSurveyResponses = allSurveyResponses[(page - 1) * pageSize : (page - 1) * pageSize + pageSize]

        employeeData = await self._employeeRepo.GetAsync()

        # Group by EmployeeEmail
        groups = {}
        for response in pagedSurveyResponses:
            groups.setdefault(response.EmployeeEmail, []).append(response)

        async def select_group(group_items):
            survey_id_1 = [r for r in group_items if r.SurveyId == 1]
            lastSubmissionDateStr = max((r.SubmissionDate for r in survey_id_1), default=None)
            lastSubmissionTimeStr = max((r.SubmissionTime for r in survey_id_1), default=None)
            firstResponse = group_items[0]
            emp = next(
                (e for e in employeeData if e.EmployeeEmail.lower() == firstResponse.EmployeeEmail.lower()),
                None
            )

            responses = []
            for response in sorted(group_items, key=lambda r: r.SurveyId):
                question = await self.GetSurveyQuestionById(response.SurveyId, category)
                sqr = SurveyQuestionResponse()
                sqr.Question = question if question else "Unknown"
                sqr.Response = response.UserResponse
                responses.append(sqr)

            result = AggregatedSurveyResponse()
            result.EmployeeName = emp.EmployeeName if emp else "Unknown"
            result.EmployeeEmail = emp.EmployeeEmail if emp else "Unknown"
            result.EmployeeLocation = emp.EmployeeLocation if emp else "Unknown"
            result.Band = emp.Grade if emp else "Unknown"
            result.SurveyCategory = firstResponse.SurveyCategory
            result.Department = emp.FunctionalArea if emp else "Unknown"
            result.SubmissionDate = lastSubmissionDateStr
            result.EmployeeType = emp.EmployeeType if emp else "Unknown"
            result.DateOfJoining = emp.EmployeeDOJ if emp else "Unknown"
            result.EmployeeId = emp.EmployeeId if emp else "Unknown"
            result.GroupCompany = emp.GroupCompany if emp else "Unknown"
            result.Responses = responses
            result.SubmissionTime = lastSubmissionTimeStr
            return result

        # Mirrors C#'s Task.WhenAll — runs all groups concurrently
        tasks = [select_group(group_items) for group_items in groups.values()]
        aggregatedResponses = await asyncio.gather(*tasks)

        pagedResult = PagedResult()
        pagedResult.Data = list(aggregatedResponses)
        pagedResult.TotalRecords = totalRecords
        pagedResult.TotalPages = totalPages
        pagedResult.CurrentPage = page
        pagedResult.PageSize = pageSize
        return pagedResult

    async def GetSurveyQuestionById(self, id: int, category: str) -> Optional[str]:
        survey = next(
            (x for x in (await self._surveyRepo.GetAsync()) if x.Category == category and x.ID == id),
            None
        )
        return survey.Question if survey else None


# ---------------------------------------------------------------------------
# Placeholder model classes – replace with your actual models
# ---------------------------------------------------------------------------

class SurveyQuestionResponse:
    Question: str = ""
    Response: str = ""

class AggregatedSurveyResponse:
    EmployeeName: str = ""
    EmployeeEmail: str = ""
    EmployeeLocation: str = ""
    Band: str = ""
    SurveyCategory: str = ""
    Department: str = ""
    SubmissionDate: str = ""
    EmployeeType: str = ""
    DateOfJoining: str = ""
    EmployeeId: str = ""
    GroupCompany: str = ""
    Responses: list = []
    SubmissionTime: str = ""

class PagedResult:
    Data: list = []
    TotalRecords: int = 0
    TotalPages: int = 0
    CurrentPage: int = 0
    PageSize: int = 0