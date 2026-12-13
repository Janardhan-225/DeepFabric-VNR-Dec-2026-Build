from datetime import datetime, timedelta

from app.dispatch.models import Task

LEASE = timedelta(seconds=60)
RETRY_STEP = timedelta(seconds=30)
MAX_ATTEMPTS = 4
AGING = timedelta(minutes=20)


def is_urgent(task: Task, now: datetime) -> bool:
    return task.priority == "URGENT" or now - task.created_at > AGING


def sort_order(task: Task, now: datetime) -> tuple[bool, datetime, int]:
    return (not is_urgent(task, now), task.created_at, task.id)
