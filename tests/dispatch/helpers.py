import os
import httpx

url = os.getenv("BASE_URL", "http://localhost:8080")
client = httpx.Client(base_url=url + "/api/v1/", timeout=30)
day = "2026-12-12T"


def call(path, code=200, error=None, **body):
    if body or path.endswith(("/reset", "/requeue")):
        response = client.post(path, json=body)
    else:
        response = client.get(path)
    assert response.status_code == code, response.text
    if code == 204:
        assert response.content == b""
        return
    data = response.json()
    if error:
        assert data == {"statusCode": code, "message": error}
        return
    assert data["statusCode"] == code and data["message"] == "SUCCESS"
    return data["data"]


def at(time):
    call("_test/clock", 204, now=day + time + "Z")


def reset():
    call("_test/reset", 204)
    at("09:00:00")


def create(order="x", priority="NORMAL"):
    return call("tasks", 201, order_id=order, location=" A1 ", priority=priority)["task_id"]


def claim(worker="A", code=200, error=None):
    return call("tasks/claim", code, error, worker_id=worker)


def act(task, action, worker="A", code=200, error=None, **fields):
    return call(f"tasks/{task}/{action}", code, error, worker_id=worker, **fields)


def escalate(worker="A", reason="shelf is empty", hour="09"):
    task = create()
    for attempt, minute in enumerate(["00:00", "00:30", "01:30", "03:00"], 1):
        at(hour + ":" + minute)
        assert claim(worker)["task_id"] == task
        result = act(task, "fail", worker, reason=reason)
        assert result["attempts"] == attempt
    assert result["status"] == "NEEDS_SUPERVISOR"
    return task
