from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=4, max_length=50)
    password: str = Field(min_length=6, max_length=64)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenRefreshRequest(BaseModel):
    refreshToken: str


class AuthTokenResponse(BaseModel):
    accessToken: str
    refreshToken: str


class CategoryUpsertRequest(BaseModel):
    type: int
    name: str
    icon: Optional[str] = None
    sort: Optional[int] = 0


class CategoryOut(BaseModel):
    id: int
    userId: int
    type: int
    name: str
    icon: Optional[str] = None
    sort: int
    createdAt: datetime
    updatedAt: datetime

    model_config = {"from_attributes": True}


class CategoryDeleteResult(BaseModel):
    deleted: bool
    pendingTransactionCount: int


class CategoryMigrateRequest(BaseModel):
    targetCategoryId: int


class TransactionUpsertRequest(BaseModel):
    type: int
    amount: Decimal
    categoryId: int
    note: Optional[str] = None
    occurredAt: datetime


class TransactionOut(BaseModel):
    id: int
    type: int
    amount: Decimal
    categoryId: int
    categoryName: str
    categoryIcon: Optional[str] = None
    note: Optional[str] = None
    occurredAt: datetime


class VoiceTransactionRequest(BaseModel):
    mode: str = "voice"
    voiceText: Optional[str] = None
    occurredAt: Optional[datetime] = None


class VoiceTransactionResult(BaseModel):
    saved: bool
    transactionIds: list[int]


class TemplateUpsertRequest(BaseModel):
    type: int
    amount: Optional[Decimal] = None
    categoryId: int
    note: Optional[str] = None
    sort: Optional[int] = 0


class TemplateOut(BaseModel):
    id: int
    type: int
    amount: Optional[Decimal] = None
    categoryId: int
    categoryName: str
    categoryIcon: Optional[str] = None
    note: Optional[str] = None
    sort: int


class StatsSummary(BaseModel):
    totalIncome: Decimal
    totalExpense: Decimal
    balance: Decimal


class TrendPoint(BaseModel):
    period: str
    amount: Decimal


class CategoryStat(BaseModel):
    categoryId: int
    categoryName: str
    amount: Decimal
