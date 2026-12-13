from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.core import clock
from app.core.responses import ApiError
from app.dispatch import rules, schemas
from app.dispatch.models import Task


def release_expired(db: Session, now: datetime) -> None:
    db.execute(
        update(Task)
        .where(Task.status == "CLAIMED", Task.lease_expires_at <= now)
        .values(status="QUEUED", claimed_by=None, lease_expires_at=None)
    )


@contextmanager
def operation(db: Session, *, cleanup=True) -> Iterator[datetime]:
    # The upsert holds one exclusive row lock until commit across all processes.
    # This prevents competing selections, at the cost of serializing even reads.
    error = None
    with db.begin():
        if db.get_bind().dialect.name == "sqlite":
            db.execute(text("INSERT INTO dispatch_lock (id) VALUES (1) ON CONFLICT(id) DO UPDATE SET id=1"))
        else:
            db.execute(text("INSERT INTO dispatch_lock (id) VALUES (1) ON DUPLICATE KEY UPDATE id = id"))
        now = clock.now()
        if cleanup:
            release_expired(db, now)
        try:
            yield now
        except ApiError as exc:
            # Business checks precede edits. Commit the expiry cleanup even on refusal.
            error = exc
    if error:
        raise error


def output(task: Task) -> schemas.Task:
    return schemas.Task.model_validate(task, from_attributes=True)


def _find(db: Session, task_id: str) -> Task:
    if not (task_id.isascii() and task_id.isdecimal() and len(task_id) <= 10):
        raise ApiError(404, "TASK_NOT_FOUND")
    task = db.get(Task, int(task_id))
    if task is None or str(task.id) != task_id:
        raise ApiError(404, "TASK_NOT_FOUND")
    return task


def create(db: Session, body: schemas.TaskCreate) -> schemas.Task:
    with operation(db) as now:
        task = Task(**body.model_dump(), status="QUEUED", attempts=0,
                    created_at=now, available_at=now)
        db.add(task)
        db.flush()
        return output(task)


def get_task(db: Session, task_id: str) -> schemas.Task:
    with operation(db):
        return output(_find(db, task_id))


def list_tasks(db: Session, status: schemas.Status | None, worker_id: str | None):
    with operation(db) as now:
        query = select(Task).order_by(Task.created_at, Task.id)
        if status is not None:
            query = query.where(Task.status == status)
        if worker_id is not None:
            query = query.where(Task.claimed_by == worker_id)
        return [output(task) for task in db.scalars(query)], now


def claim(db: Session, worker_id: str) -> schemas.Task | None:
    with operation(db) as now:
        held = select(Task.id).where(Task.status == "CLAIMED", Task.claimed_by == worker_id)
        if db.scalar(held) is not None:
            raise ApiError(409, "ALREADY_HOLDING_TASK")

        ready = select(Task).where(Task.status == "QUEUED", Task.available_at <= now)
        task = min(db.scalars(ready), key=lambda t: rules.sort_order(t, now), default=None)
        if task is None:
            return None
        task.status = "CLAIMED"
        task.claimed_by = worker_id
        task.last_worker_id = worker_id
        task.lease_expires_at = now + rules.LEASE
        return output(task)


def _require_holder(task: Task, worker_id: str) -> None:
    if task.status == "QUEUED" and task.last_worker_id == worker_id:
        raise ApiError(409, "CLAIM_EXPIRED")
    if task.status != "CLAIMED" or task.claimed_by != worker_id:
        raise ApiError(409, "NOT_YOUR_TASK")


def heartbeat(db: Session, task_id: str, worker_id: str) -> schemas.Task:
    with operation(db) as now:
        task = _find(db, task_id)
        _require_holder(task, worker_id)
        task.lease_expires_at = now + rules.LEASE
        return output(task)


def complete(db: Session, task_id: str, worker_id: str) -> schemas.Task:
    with operation(db):
        task = _find(db, task_id)
        if task.status == "DONE":
            if task.claimed_by != worker_id:
                raise ApiError(409, "ALREADY_DONE")
            return output(task)

        late = task.status == "QUEUED" and task.last_worker_id == worker_id
        if not late:
            _require_holder(task, worker_id)
        task.status = "DONE"
        task.claimed_by = worker_id
        task.lease_expires_at = None
        return output(task)


def fail(db: Session, task_id: str, worker_id: str, reason: str | None) -> schemas.Task:
    with operation(db) as now:
        task = _find(db, task_id)
        _require_holder(task, worker_id)
        task.last_failed_by = worker_id
        task.last_fail_reason = reason
        task.claimed_by = None
        task.last_worker_id = None
        task.lease_expires_at = None
        task.attempts += 1
        if task.attempts >= rules.MAX_ATTEMPTS:
            task.status = "NEEDS_SUPERVISOR"
        else:
            task.status = "QUEUED"
            task.available_at = now + rules.RETRY_STEP * task.attempts
        return output(task)


def requeue(db: Session, task_id: str) -> schemas.Task:
    with operation(db) as now:
        task = _find(db, task_id)
        requeue_task(task, now)
        return output(task)


def requeue_task(task: Task, now: datetime) -> None:
    if task.status != "NEEDS_SUPERVISOR":
        raise ApiError(409, "NOT_NEEDS_SUPERVISOR")
    task.status = "QUEUED"
    task.attempts = 0
    task.last_worker_id = None
    task.available_at = now
