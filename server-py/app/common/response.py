from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int
    message: str
    data: Optional[T] = None

    @staticmethod
    def ok(data: Any = None) -> dict:
        return {"code": 0, "message": "ok", "data": data}

    @staticmethod
    def fail(code: int, message: str) -> dict:
        return {"code": code, "message": message, "data": None}


class PageResponse(BaseModel, Generic[T]):
    page: int
    size: int
    total: int
    records: list[T]
