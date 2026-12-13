from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.responses import ok
from app.dispatch import service
from app.dispatch.schemas import FailIn, Identifier, Status, TaskCreate, WorkerIn

router = APIRouter(prefix="/tasks", tags=["dispatch"])
Database = Annotated[Session, Depends(get_db)]


@router.post("", status_code=201)
def create(body: TaskCreate, db: Database):
    return ok(service.create(db, body), 201)


@router.get("")
def list_tasks(db: Database, status: Status | None = None, worker_id: Identifier | None = None):
    tasks, now = service.list_tasks(db, status, worker_id)
    response = ok(tasks)
    response.headers["X-Dispatch-Time"] = now.isoformat() + "Z"
    return response


@router.post("/claim", responses={204: {"description": "Nothing to hand out"}})
def claim(body: WorkerIn, db: Database):
    task = service.claim(db, body.worker_id)
    return Response(status_code=204) if task is None else ok(task)


@router.get("/{task_id}")
def get_task(task_id: str, db: Database):
    return ok(service.get_task(db, task_id))


@router.post("/{task_id}/heartbeat")
def heartbeat(task_id: str, body: WorkerIn, db: Database):
    return ok(service.heartbeat(db, task_id, body.worker_id))


@router.post("/{task_id}/complete")
def complete(task_id: str, body: WorkerIn, db: Database):
    return ok(service.complete(db, task_id, body.worker_id))


@router.post("/{task_id}/fail")
def fail(task_id: str, body: FailIn, db: Database):
    return ok(service.fail(db, task_id, body.worker_id, body.reason if 'reason' in body.model_fields_set else None))


@router.post("/{task_id}/requeue")
def requeue(task_id: str, db: Database):
    return ok(service.requeue(db, task_id))
