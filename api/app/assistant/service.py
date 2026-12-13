from app.assistant.filters import describe, match_task
from sqlalchemy import select

from app.assistant import provider
from app.assistant.models import AssistantLog
from app.core.responses import ApiError
from app.dispatch import service as dispatch
from app.dispatch.models import Task


def search(db, intent, now):
    if intent.action == "unsupported":
        return [], "Unsupported question. I can find or count tasks by picker, status, order, location or priority, and preview a requeue."

    tasks = db.scalars(select(Task).order_by(Task.created_at, Task.id)).all()
    worker = intent.worker_id
    if worker:
        names = set()
        for task in tasks:
            for name in (task.claimed_by, task.last_worker_id, task.last_failed_by):
                if name and name.casefold() == worker.casefold():
                    names.add(name)
        # Only a read-only lookup can use an unambiguous spelling correction.
        if worker not in names:
            if intent.action != "find" or not names:
                return [], f"No tasks are recorded for picker {worker}."
            if len(names) > 1:
                return [], "Use the exact picker ID. Possible matches include " + ", ".join(sorted(names)) + "."
            worker = names.pop()

    matches = []
    for task in tasks:
        match = match_task(task, intent, worker, now)
        if match:
            matches.append(match)

    answer = describe(matches)
    if not matches:
        if intent.action == "requeue":
            answer += " Only tasks in Needs supervisor after four failures can be requeued."
        elif worker and intent.condition == "stuck":
            answer = f"No stuck tasks for {worker}."
    elif intent.action == "requeue":
        answer += " Select the tasks to return to Waiting. Confirmation resets their attempts to zero."
    if intent.item_keyword:
        answer = f"Tasks store no item name, so I cannot identify {intent.item_keyword}. " + answer
    if worker and worker != intent.worker_id:
        answer = f"Showing results for {worker}. " + answer
    return matches, answer


def ask(db, message):
    intent = provider.parse(message)
    with dispatch.operation(db, cleanup=False) as now:
        matches, answer = search(db, intent, now)
        ids = []
        if intent.action == "requeue":
            ids = [task["task_id"] for task in matches]
        selection = bool(ids and intent.item_keyword)
        entry = AssistantLog(created_at=now, question=message, intent=intent.model_dump(),
                             proposed_ids=ids, confirmed_ids=[])
        db.add(entry)
        db.flush()
        return dict(log_id=entry.id, answer=answer, matches=matches,
                    proposed_task_ids=[] if selection else ids, needs_selection=selection)


def confirm(db, body):
    with dispatch.operation(db) as now:
        entry = db.get(AssistantLog, body.log_id)
        if entry is None:
            raise ApiError(404, "LOG_NOT_FOUND")
        if entry.confirmed_at is not None:
            raise ApiError(409, "ALREADY_CONFIRMED")
        ids = set(body.task_ids)
        if len(ids) != len(body.task_ids) or not ids.issubset(entry.proposed_ids):
            raise ApiError(400, "VALIDATION_ERROR")

        changed = []
        skipped = []
        for task_id in body.task_ids:
            task = db.get(Task, int(task_id))
            if task is None or task.status != "NEEDS_SUPERVISOR":
                skipped.append(task_id)
                continue
            dispatch.requeue_task(task, now)
            changed.append(task_id)
        entry.confirmed_ids = changed
        entry.confirmed_at = now
        return dict(requeued_task_ids=changed, skipped_task_ids=skipped)


def history(db):
    with dispatch.operation(db, cleanup=False):
        rows = db.scalars(select(AssistantLog).order_by(AssistantLog.id.desc()))
        return [dict(log_id=row.id, created_at=row.created_at.isoformat() + "Z",
                     question=row.question, intent=row.intent, proposed_ids=row.proposed_ids,
                     confirmed_ids=row.confirmed_ids,
                     confirmed_at=row.confirmed_at.isoformat() + "Z" if row.confirmed_at else None)
                for row in rows]
