from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator

MAX_TEXT_CHARS = 1000


class TranslateRequest(BaseModel):
    source_lang: str = Field(min_length=1, max_length=16)
    target_lang: str = Field(min_length=1, max_length=16)
    text: str = Field(max_length=MAX_TEXT_CHARS)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("text must not be blank")
        return v


class TranslateStatus(str, Enum):
    ok = "ok"
    unavailable = "unavailable"


class TranslateResponse(BaseModel):
    status: TranslateStatus
    source_lang: str
    target_lang: str
    translation: str | None = None
    provider: str | None = None
    model_version: str | None = None
    message: str | None = None


class HealthResponse(BaseModel):
    status: str
    provider_configured: bool
