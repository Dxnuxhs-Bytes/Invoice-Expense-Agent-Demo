from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


EscalationPriority = Literal["low", "medium", "high", "critical"]
EscalationStatus = Literal["open", "in_progress", "resolved"]


class EscalationCreate(BaseModel):
    invoice_id: int = Field(gt=0)
    reason: str = Field(min_length=5, max_length=5000)
    priority: EscalationPriority = "medium"
    assigned_to_user_id: int | None = Field(default=None, gt=0)


class EscalationAssign(BaseModel):
    assigned_to_user_id: int = Field(gt=0)


class EscalationStatusUpdate(BaseModel):
    status: EscalationStatus
    resolution_notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def require_resolution_notes(self):
        if self.status == "resolved":
            if not self.resolution_notes or not self.resolution_notes.strip():
                raise ValueError(
                    "Resolution notes are required when resolving an escalation."
                )
        return self


class EscalationCommentCreate(BaseModel):
    comment: str = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def validate_comment(self):
        if not self.comment.strip():
            raise ValueError("Comment cannot contain only whitespace.")
        return self


class EscalationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    created_by_user_id: int
    assigned_to_user_id: int | None
    reason: str
    priority: str
    status: str
    resolution_notes: str | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class EscalationCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    escalation_id: int
    author_user_id: int
    comment: str
    created_at: datetime
