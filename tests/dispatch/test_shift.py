from .helpers import act, at, call, claim, create, day, escalate, reset


def test_morning():
    first = create("88001")
    at("09:01:00")
    second = create("88002")
    at("09:02:00")
    urgent = create("88003", "URGENT")
    at("09:03:00")
    for name, task in [("Anil", urgent), ("Bina", first), ("Chetan", second)]:
        picked = claim(name)
        assert picked["task_id"] == task
        assert picked["lease_expires_at"] == day + "09:04:00Z"
    at("09:03:10")
    assert call("tasks/" + first)["claimed_by"] == "Bina"
    at("09:03:20")
    claim("Anil", 409, "ALREADY_HOLDING_TASK")
    at("09:03:40")
    for name, task in [("Anil", urgent), ("Chetan", second)]:
        assert act(task, "heartbeat", name)["lease_expires_at"] == day + "09:04:40Z"
    assert act(urgent, "complete", "Anil")["status"] == "DONE"
    at("09:04:00")
    failed = act(second, "fail", "Chetan", reason="shelf is empty")
    assert failed["available_at"] == day + "09:04:30Z"
    assert call("tasks?status=QUEUED")[0]["task_id"] == first
    at("09:10:00")
    assert act(first, "complete", "Bina")["status"] == "DONE"
    for time in ["09:10:00", "09:11:00", "09:12:30"]:
        at(time)
        assert claim("Chetan")["task_id"] == second
        failed = act(second, "fail", "Chetan", reason="shelf is empty")
    assert failed["status"] == "NEEDS_SUPERVISOR"
    assert call(f"tasks/{second}/requeue")["attempts"] == 0
    reset()
    at("09:39:00")
    old = create()
    at("09:55:00")
    create(priority="URGENT")
    at("10:00:00")
    assert claim()["task_id"] == old


def test_expiry_cleanup_survives_refusal():
    task = create()
    claim()
    at("09:00:59.999")
    assert call("tasks/" + task)["status"] == "CLAIMED"
    at("09:01:00")
    act(task, "heartbeat", "A", 409, "CLAIM_EXPIRED")
    at("09:00:59.999")
    assert call("tasks/" + task)["status"] == "QUEUED"
    at("09:01:01")
    act(task, "fail", "A", 409, "CLAIM_EXPIRED")
    assert call("tasks/" + task)["attempts"] == 0


def test_retry_and_duplicate_reports():
    task = create()
    claim()
    act(task, "fail")
    for action in ["fail", "complete"]:
        act(task, action, "A", 409, "NOT_YOUR_TASK")
    at("09:00:29.999")
    claim(code=204)
    at("09:00:30")
    assert claim()["attempts"] == 1


def test_requeue_preserves_age():
    task = escalate()
    at("09:21:00")
    result = call(f"tasks/{task}/requeue")
    assert result["attempts"] == 0 and result["status"] == "QUEUED"
    assert result["created_at"] == day + "09:00:00Z"
    assert result["available_at"] == day + "09:21:00Z"
    call(f"tasks/{task}/requeue", 409, "NOT_NEEDS_SUPERVISOR")
    create(priority="URGENT")
    assert claim()["task_id"] == task


def test_aging():
    create()
    at("09:20:00")
    create(priority="URGENT")
    assert claim()["priority"] == "URGENT"
    create(priority="URGENT")
    at("09:20:01")
    assert claim("B")["priority"] == "NORMAL"


def test_late_completion_with_another_claim():
    task = create(" x ")
    claim(" A ")
    at("09:01:00")
    other = create(" x ", "URGENT")
    assert claim()["task_id"] == other
    done = act(task, "complete")
    assert done["status"] == "DONE" and done["claimed_by"] == "A"
    assert done["order_id"] == " x " and done["location"] == " A1 "
    assert act(task, "complete") == done
    act(task, "complete", "a", 409, "ALREADY_DONE")
    assert call("tasks?worker_id=a") == []
    assert len(call("tasks?worker_id=%20A%20&status=CLAIMED")) == 1


def test_reassigned_then_expired():
    task = create()
    claim()
    at("09:01:00")
    claim("B")
    act(task, "complete", "A", 409, "NOT_YOUR_TASK")
    at("09:02:00")
    act(task, "complete", "A", 409, "NOT_YOUR_TASK")
    assert act(task, "complete", "B")["status"] == "DONE"


def test_errors():
    claim(" ", 400, "VALIDATION_ERROR")
    call("tasks?status=no", 400, "VALIDATION_ERROR")
    for task in ["abc", "99"]:
        call("tasks/" + task, 404, "TASK_NOT_FOUND")
    for reason in [None, "x" * 256]:
        act("abc", "fail", "A", 400, "VALIDATION_ERROR", reason=reason)
    for field, value in [("priority", "LOW"), ("location", ""), ("order_id", "x" * 256)]:
        body = dict(order_id="a", location="b", priority="NORMAL")
        body[field] = value
        call("tasks", 400, "VALIDATION_ERROR", **body)
