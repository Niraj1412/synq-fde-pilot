from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    revision: int = Field(gt=0)
    operation: Literal["upsert", "withdraw"]
    supplier: str | None = None
    visibility: Literal["operations", "finance"] | None = None
    excerpt: str | None = None

    @model_validator(mode="after")
    def validate_operation_fields(self) -> "Event":
        content = (self.supplier, self.visibility, self.excerpt)
        if self.operation == "upsert" and any(value is None for value in content):
            raise ValueError("supplier, visibility and excerpt are required for upsert")
        content_fields = {"supplier", "visibility", "excerpt"}
        if self.operation == "withdraw" and self.model_fields_set & content_fields:
            raise ValueError("supplier, visibility and excerpt must be omitted for withdraw")
        return self


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier: str = Field(min_length=1)
    question: str = Field(min_length=1)


class Citation(BaseModel):
    document_id: str
    revision: int
    line: str


class AnswerResponse(BaseModel):
    status: Literal["answered", "insufficient_evidence", "conflicting_evidence"]
    net_days: int | None = None
    citations: list[Citation]

