from datetime import datetime

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AssistantQuestion(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def trim_question(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be empty.")
        return value


class AssistantSource(BaseModel):
    title: str
    category: str
    source: str | None = None


class AssistantResponse(BaseModel):
    answer: str
    sources: list[AssistantSource]


class SymptomCheckRequest(BaseModel):
    age_group: Literal[
        "under_3_months", "3_to_6_months", "child_6_months_to_17_years",
        "adult_18_to_64", "adult_65_plus", "prefer_not_to_say",
    ]
    symptoms: str = Field(..., min_length=3, max_length=1500)
    duration: str = Field(..., min_length=1, max_length=100)
    temperature_c: float | None = Field(default=None, ge=30, le=45)

    @field_validator("symptoms", "duration")
    @classmethod
    def trim_nonempty(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value


class SymptomCheckResponse(BaseModel):
    urgency: Literal["emergency_now", "urgent_medical_review", "contact_clinician"]
    message: str
    next_steps: list[str]
    sources: list[AssistantSource]


class KnowledgeIngestRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: str = Field(default="general", min_length=2, max_length=80)
    source: str | None = Field(default=None, max_length=300)
    content: str = Field(..., min_length=20, max_length=50000)


class KnowledgeStatusUpdate(BaseModel):
    is_active: bool


class KnowledgeChunkResponse(BaseModel):
    id: int
    title: str
    category: str
    source: str | None = None
    content: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
