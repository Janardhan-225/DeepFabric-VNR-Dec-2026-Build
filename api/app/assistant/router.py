from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.assistant import service
from app.assistant.schemas import Ask, Confirm
from app.core.db import get_db
from app.core.responses import ok

router = APIRouter(prefix="/assistant", tags=["assistant"])
Database = Annotated[Session, Depends(get_db)]


@router.post("/ask")
def ask(body: Ask, db: Database):
    return ok(service.ask(db, body.message))


@router.post("/confirm")
def confirm(body: Confirm, db: Database):
    return ok(service.confirm(db, body))


@router.get("/log")
def history(db: Database):
    return ok(service.history(db))
