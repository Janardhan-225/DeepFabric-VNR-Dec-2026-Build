from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Status = Literal["QUEUED", "CLAIMED", "DONE", "NEEDS_SUPERVISOR"]


class TaskCreate(BaseModel):
    order_id: str = Field(min_length=1, max_length=255, pattern=r'\S')
    location: str = Field(min_length=1, max_length=255, pattern=r'\S')
    priority: Literal["URGENT", "NORMAL"]


class WorkerIn(BaseModel):
    worker_id: Identifier


class FailIn(WorkerIn):
    reason: str = Field(default="", max_length=255)


class Task(TaskCreate):
    task_id: str
    status: Status
    attempts: int
    claimed_by: str | None
    lease_expires_at: datetime | None
    created_at: datetime
    available_at: datetime

    @field_validator("created_at", "available_at", "lease_expires_at")
    @classmethod
    def as_utc(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=timezone.utc) if value is not None else None
