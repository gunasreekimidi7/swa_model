from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import datetime, timezone

class QuizSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quiz_version: str = Field(max_length=30)
    model_version: str = Field(max_length=50)
    research_consent: Literal[True]
    consent_policy_version: str = Field(max_length=40)
    consent_at: datetime
    answers: dict[str, list[int]]
    session_id: str | None = Field(default=None, pattern=r"^[a-f0-9-]{36}$")

    @field_validator("consent_at")
    @classmethod
    def valid_consent_time(cls, value):
        now = datetime.now(timezone.utc)
        if value.tzinfo is None or value > now or (now - value).total_seconds() > 86400:
            raise ValueError("Consent timestamp must be recent and timezone-aware.")
        return value

class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    submission_id: str | None = Field(default=None, max_length=36)
    research_consent: bool = False
    quiz_rating: int | None = Field(default=None, ge=1, le=5)
    question_clarity_rating: int | None = Field(default=None, ge=1, le=5)
    result_relatability_rating: int | None = Field(default=None, ge=1, le=5)
    liked_feedback: str | None = Field(default=None, max_length=500)
    improvement_feedback: str | None = Field(default=None, max_length=500)
    recommendation: Literal["Yes", "Maybe", "No"] | None = None
    additional_feedback: str | None = Field(default=None, max_length=1000)

    @field_validator("liked_feedback", "improvement_feedback", "additional_feedback")
    @classmethod
    def strip_text(cls, value):
        return value.strip() if value is not None else None

class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_name: Literal["page_view", "quiz_start", "question_view", "question_skip", "quiz_complete", "result_view", "result_share_click", "feedback_open", "feedback_submit", "social_click", "quiz_restart"]
    session_id: str | None = Field(default=None, pattern=r"^[a-f0-9-]{36}$")
    page_path: str = Field(default="/", max_length=100)
    quiz_version: str | None = Field(default=None, max_length=30)
    model_version: str | None = Field(default=None, max_length=50)
    analytics_consent: Literal[True]
    analytics_consent_version: str = Field(max_length=40)
    analytics_consent_at: datetime
    properties: dict[str, Any] = Field(default_factory=dict)
    source: Literal["Instagram", "LinkedIn", "WhatsApp", "Direct", "Search", "Other"] | None = None
    campaign: dict[str, str] = Field(default_factory=dict)

    @field_validator("properties")
    @classmethod
    def safe_properties(cls, value):
        if len(value) > 10 or len(str(value)) > 500:
            raise ValueError("Event properties are too large.")
        allowed = {"question_id", "option_count", "rating", "destination"}
        if set(value) - allowed:
            raise ValueError("Unsupported event property.")
        bounds = {"question_id": (0,19), "option_count": (0,8), "rating": (1,5)}
        for key, (minimum, maximum) in bounds.items():
            if key in value and (type(value[key]) is not int or not minimum <= value[key] <= maximum):
                raise ValueError(f"Invalid {key} property.")
        if "destination" in value and value["destination"] not in {"Instagram","LinkedIn","WhatsApp"}:
            raise ValueError("Invalid destination property.")
        return value

    @field_validator("page_path")
    @classmethod
    def safe_page_path(cls, value):
        if not value.startswith("/") or any(char in value for char in "?#"):
            raise ValueError("Page path must be a local path without query data.")
        return value

    @field_validator("analytics_consent_at")
    @classmethod
    def valid_analytics_consent_time(cls, value):
        if value.tzinfo is None or value > datetime.now(timezone.utc):
            raise ValueError("Analytics consent timestamp must be timezone-aware and not in the future.")
        return value
