"""API 请求与响应模型（Pydantic v2）。"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Any = None


# ---------------------------------------------------------------------------
# 认证
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    nickname: str | None = Field(default=None, max_length=64)
    privacy_policy_version: str = "1.0"
    accept_privacy_policy: bool = False
    guest_token: str | None = None
    invite_code: str | None = Field(default=None, max_length=16)

    @field_validator("accept_privacy_policy")
    @classmethod
    def must_accept(cls, v: bool) -> bool:
        if not v:
            raise ValueError("需阅读并同意隐私政策")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    is_guest: bool = False


class UserOut(BaseModel):
    id: uuid.UUID
    email: str | None
    nickname: str
    avatar_url: str | None
    is_admin: bool
    is_guest: bool = False
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# 档案
# ---------------------------------------------------------------------------


class BirthDataInput(BaseModel):
    birth_date: date
    birth_time: time | None = None
    calendar_type: str = "gregorian"
    lunar_date: dict[str, int] | None = None
    birth_timezone: str = "Asia/Shanghai"
    location_name: str | None = None
    longitude: float | None = Field(default=None, ge=-180, le=180)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    time_accuracy: str = "exact"
    true_solar_time: bool = False
    zi_day_rule: str = "zi_chu"

    @field_validator("time_accuracy")
    @classmethod
    def check_accuracy(cls, v: str) -> str:
        if v not in ("exact", "estimated", "unknown"):
            raise ValueError("time_accuracy 只能为 exact/estimated/unknown")
        return v

    @field_validator("zi_day_rule")
    @classmethod
    def check_zi_rule(cls, v: str) -> str:
        if v not in ("zi_chu", "zi_zheng"):
            raise ValueError("zi_day_rule 只能为 zi_chu/zi_zheng")
        return v


class ProfileCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=64)
    relationship_type: str = "self"
    gender: str = "male"
    is_primary: bool = False
    visibility: str = "private"
    note: str | None = None
    birth_data: BirthDataInput


class ProfileUpdate(BaseModel):
    display_name: str | None = None
    relationship_type: str | None = None
    gender: str | None = None
    is_primary: bool | None = None
    visibility: str | None = None
    note: str | None = None
    birth_data: BirthDataInput | None = None


class BirthDataOut(BaseModel):
    birth_date: date
    birth_time: time | None
    calendar_type: str
    birth_timezone: str
    location_name: str | None
    longitude: float | None
    latitude: float | None
    time_accuracy: str
    true_solar_time: bool
    zi_day_rule: str

    model_config = {"from_attributes": True}


class ProfileOut(BaseModel):
    id: uuid.UUID
    display_name: str
    relationship_type: str
    gender: str
    is_primary: bool
    visibility: str
    status: str
    created_at: datetime
    birth_data: BirthDataOut | None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# 计算
# ---------------------------------------------------------------------------


class CalculateRequest(BaseModel):
    profile_id: uuid.UUID
    rule_version: str | None = None
    school: str = "zhongzhou"
    house_system: str = "porphyry"
    horoscope_date: str | None = None


class TarotDrawRequest(BaseModel):
    profile_id: uuid.UUID | None = None
    spread_code: str = "three"
    question: str = Field(default="", max_length=500)
    topic: str = "general"


class CalculationOut(BaseModel):
    chart_id: uuid.UUID | None
    engine_type: str
    rule_version: str
    engine_version: str
    result: dict[str, Any]
    validation_issues: list[str] = []


# ---------------------------------------------------------------------------
# 报告 / 任务
# ---------------------------------------------------------------------------


class ReportCreate(BaseModel):
    profile_id: uuid.UUID
    engine_type: str
    report_type: str = "full"
    title: str | None = None
    question: str | None = None


class ReportOut(BaseModel):
    id: uuid.UUID
    title: str
    engine_type: str
    report_type: str
    status: str
    is_paid: bool
    created_at: datetime
    content_json: dict[str, Any] | None = None
    task_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}


class TaskOut(BaseModel):
    id: uuid.UUID
    task_type: str
    status: str
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# 对话
# ---------------------------------------------------------------------------


class ChatSessionCreate(BaseModel):
    agent_code: str = "xingming"
    profile_id: uuid.UUID | None = None
    engine_type: str | None = None
    topic: str = "general"
    title: str | None = None


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


# ---------------------------------------------------------------------------
# 商业
# ---------------------------------------------------------------------------


class OrderCreate(BaseModel):
    product_code: str
    price_code: str = "standard"
    target_id: uuid.UUID | None = None
    idempotency_key: str | None = None


class PaymentCreate(BaseModel):
    order_id: uuid.UUID
    provider: str = "mock"
    return_url: str | None = None


class RelationshipCreate(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    relation_type: str = "love"
    engine_type: str = "bazi"
    self_profile_id: uuid.UUID
    partner_profile_id: uuid.UUID
    partner_consent_granted: bool = False
