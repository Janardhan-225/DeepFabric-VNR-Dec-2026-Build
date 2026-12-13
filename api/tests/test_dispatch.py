from datetime import datetime, timedelta, timezone

from app.core.db import SessionLocal
from app.dispatch.models import Task

BASE = "/api/v1"
TASKS = BASE + "/tasks"
WORKER = {"worker_id": "A"}


def set_time(client, seconds):
    now = datetime(2026, 12, 12, tzinfo=timezone.utc) + timedelta(seconds=seconds)
    assert client.post(BASE + "/_test/clock", json={"now": now.isoformat()}).status_code == 204


def create(client, priority="NORMAL"):
    body = {"order_id": "x", "location": "bin", "priority": priority}
    response = client.post(TASKS, json=body)
    assert response.status_code == 201
    return response.json()["data"]["task_id"]


def claim(client, worker="A"):
    return client.post(TASKS + "/claim", json={"worker_id": worker})


def test_expiry_and_late_completion(client):
    set_time(client, 0)
    path = TASKS + "/" + create(client)
    assert claim(client, " A ").json()["data"]["claimed_by"] == "A"
    assert claim(client).json()["message"] == "ALREADY_HOLDING_TASK"
    set_time(client, 30)
    assert client.post(path + "/heartbeat", json=WORKER).json()["data"]["lease_expires_at"] == "2026-12-12T00:01:30Z"
    set_time(client, 90)
    for action in ("heartbeat", "fail"):
        assert client.post(path + "/" + action, json=WORKER).json()["message"] == "CLAIM_EXPIRED"
    assert client.get(path).json()["data"]["status"] == "QUEUED"
    create(client, "URGENT")
    assert claim(client).status_code == 200
    done = client.post(path + "/complete", json=WORKER)
    assert done.json()["data"]["status"] == "DONE"
    assert client.post(path + "/complete", json=WORKER).json() == done.json()
    assert client.post(path + "/complete", json={"worker_id": "a"}).json()["message"] == "ALREADY_DONE"
    assert len(client.get(TASKS + "?worker_id=A").json()["data"]) == 2
    assert client.get(TASKS + "?worker_id=a").json()["data"] == []


def test_failures(client):
    set_time(client, 0)
    path = TASKS + "/" + create(client)
    for attempt, second in enumerate([0, 30, 90, 180], 1):
        set_time(client, second)
        assert claim(client).status_code == 200
        result = client.post(path + "/fail", json={**WORKER, "reason": "missing"}).json()["data"]
        assert result["attempts"] == attempt
        for action in ("fail", "complete"):
            assert client.post(path + "/" + action, json=WORKER).json()["message"] == "NOT_YOUR_TASK"
        if attempt < 4:
            set_time(client, second + attempt * 30 - 1)
            empty = claim(client)
            assert empty.status_code == 204 and empty.content == b""
    assert result["status"] == "NEEDS_SUPERVISOR"
    with SessionLocal() as db:
        task = db.get(Task, int(result["task_id"]))
        assert (task.last_failed_by, task.last_fail_reason) == ("A", "missing")
    reset = client.post(path + "/requeue").json()["data"]
    assert reset["attempts"] == 0 and reset["created_at"] == result["created_at"]
    assert client.post(path + "/requeue").json()["message"] == "NOT_NEEDS_SUPERVISOR"
    assert claim(client).status_code == 200


def test_order_and_reassignment(client):
    set_time(client, 0)
    old = create(client)
    set_time(client, 1200)
    urgent = create(client, "URGENT")
    assert claim(client).json()["data"]["task_id"] == urgent
    create(client, "URGENT")
    set_time(client, 1200.000001)
    assert claim(client, "a").json()["data"]["task_id"] == old
    set_time(client, 1261)
    assert claim(client, "B").json()["data"]["task_id"] == old
    response = client.post(f"{TASKS}/{old}/complete", json={"worker_id": "a"})
    assert response.json()["message"] == "NOT_YOUR_TASK"


def test_validation(client):
    assert client.get(TASKS + "/abc").json() == {"statusCode": 404, "message": "TASK_NOT_FOUND"}
    assert client.get(TASKS + "?status=BAD").status_code == 400
    assert claim(client, " ").status_code == 400
    body = {**WORKER, "reason": "x" * 256}
    assert client.post(TASKS + "/abc/fail", json=body).status_code == 400
