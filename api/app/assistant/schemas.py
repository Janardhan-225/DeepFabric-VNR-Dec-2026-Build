from typing import Literal
from pydantic import BaseModel, Field

from app.dispatch.schemas import Identifier, Status


class Ask(BaseModel):
    message: str = Field(max_length=1000, pattern=r"\S")


class Confirm(BaseModel):
    log_id: int = Field(strict=True, gt=0, le=2147483647)
    task_ids: list[str] = Field(min_length=1)


class Intent(BaseModel, extra="forbid"):
    action: Literal["find", "requeue", "unsupported"]
    worker_id: Identifier | None
    status: Status | None
    reason_keyword: Identifier | None
    item_keyword: Identifier | None
    location: Identifier | None
    task_id: Identifier | None = None
    order_id: Identifier | None = None
    priority: Literal["URGENT", "NORMAL"] | None = None
    condition: Literal["failed", "expired", "stuck", "delayed", "ready"] | None = None
