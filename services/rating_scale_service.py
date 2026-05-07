from dataclasses import dataclass, field
from typing import Optional, List

from data.table_repository import TableRepository
from models.survey_scale import RatingScaleData, RatingChoices


@dataclass
class RatingScaleDataWithChoices:
    Scale: Optional[RatingScaleData] = field(default=None)
    Choices: List[RatingChoices] = field(default_factory=list)


class RatingScaleService:
    def __init__(self, connection_string: str):
        self._scale_repo = TableRepository(RatingScaleData, connection_string)
        self._choice_repo = TableRepository(RatingChoices, connection_string)

    async def get_scale_with_choices_by_id(self, scale_id: str) -> Optional[RatingScaleDataWithChoices]:
        scales = await self._scale_repo.get_all()
        scale = next((x for x in scales if x.ScaleId == scale_id), None)
        if scale is None:
            return None
        choices = await self._get_choices_by_scale_id(scale_id)
        return RatingScaleDataWithChoices(
            Scale=scale,
            Choices=choices
        )

    async def get_all_scales_with_choices(self) -> List[RatingScaleDataWithChoices]:
        scales = await self._scale_repo.get_all()
        result = []
        for scale in scales:
            choices = await self._get_choices_by_scale_id(scale.ScaleId)
            result.append(RatingScaleDataWithChoices(
                Scale=scale,
                Choices=choices
            ))
        return result

    async def _get_choices_by_scale_id(self, scale_id: str) -> List[RatingChoices]:
        choices = await self._choice_repo.get_all()
        return [x for x in choices if x.ScaleId == scale_id]