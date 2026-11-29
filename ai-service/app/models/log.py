from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LogEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")

    timestamp: datetime
    level: Literal["INFO", "WARN", "ERROR"]
    service: str = Field(min_length=1, max_length=100)
    event: str = Field(min_length=1, max_length=150)
    message: str = Field(min_length=1)

    environment: str | None = Field(default=None, min_length=1, max_length=50)
    requestId: str | None = Field(default=None, min_length=1, max_length=100)

    durationMs: int | None = Field(
        default=None,
        ge=0,
        le=9007199254740991
    )

    statusCode: int | None = Field(
        default=None,
        ge=100,
        le=599
    )

    error: dict | None = None
    metadata: dict | None = None

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")

        return value

    @field_validator("service", "event", "message", "environment", "requestId")
    @classmethod
    def validate_non_empty_strings(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("String fields cannot be empty or whitespace")

        return value


class LogAnalysisRequest(BaseModel):
    logs: list[LogEntry] = Field(min_length=1, max_length=500)