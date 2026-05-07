from dataclasses import dataclass, field
from typing import Generic, List, TypeVar

T = TypeVar("T")


@dataclass
class PagedResult(Generic[T]):
    Data: List[T] = field(default_factory=list)
    TotalRecords: int = field(default=0)
    TotalPages: int = field(default=0)
    CurrentPage: int = field(default=0)
    PageSize: int = field(default=0)