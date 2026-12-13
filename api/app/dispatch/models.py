from datetime import datetime

from sqlalchemy import Computed, DateTime, Index, Integer, String
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

timestamp = DateTime().with_variant(DATETIME(fsp=6), "mysql")
worker = String(255).with_variant(String(255, collation="utf8mb4_bin"), "mysql")


class DispatchLock(Base):
    __tablename__ = "dispatch_lock"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_queue", "status", "available_at", "created_at"),
        Index("uq_tasks_active_worker", "active_worker", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(255))
    priority: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16))
    attempts: Mapped[int]
    claimed_by: Mapped[str | None] = mapped_column(worker)
    last_worker_id: Mapped[str | None] = mapped_column(worker)
    last_failed_by: Mapped[str | None] = mapped_column(worker)
    last_fail_reason: Mapped[str | None] = mapped_column(String(255))
    lease_expires_at: Mapped[datetime | None] = mapped_column(timestamp)
    created_at: Mapped[datetime] = mapped_column(timestamp)
    available_at: Mapped[datetime] = mapped_column(timestamp)
    active_worker: Mapped[str | None] = mapped_column(
        worker, Computed("CASE WHEN status = 'CLAIMED' THEN claimed_by END")
    )

    @property
    def task_id(self) -> str:
        return str(self.id)
