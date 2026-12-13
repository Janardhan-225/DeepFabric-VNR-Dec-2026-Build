from datetime import datetime
from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.dispatch.models import timestamp


class AssistantLog(Base):
    __tablename__ = "assistant_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(timestamp)
    question: Mapped[str] = mapped_column(String(1000))
    intent: Mapped[dict] = mapped_column(JSON)
    proposed_ids: Mapped[list] = mapped_column(JSON)
    confirmed_ids: Mapped[list] = mapped_column(JSON)
    confirmed_at: Mapped[datetime | None] = mapped_column(timestamp)
