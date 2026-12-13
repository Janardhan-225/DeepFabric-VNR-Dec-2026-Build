from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from .helpers import act, at, call, claim, client, create, escalate


def test_same_second_order_uses_numeric_ids():
    ids = [create() for _ in range(12)]
    assert [claim(str(i))["task_id"] for i in range(12)] == ids


def test_wrong_picker_cannot_change_live_claim():
    task = create()
    original = claim("Bina")
    for action in ["heartbeat", "fail", "complete"]:
        act(task, action, "bina", 409, "NOT_YOUR_TASK")
    assert call("tasks/" + task) == original


def test_expired_retry_keeps_attempts_and_queue_position():
    task = create()
    claim()
    failed = act(task, "fail")
    at("09:00:30")
    claim("Bina")
    create()
    at("09:01:30")
    returned = claim("Chetan")
    assert returned["task_id"] == task
    assert returned["created_at"] == failed["created_at"]
    assert returned["available_at"] == failed["available_at"]
    assert returned["attempts"] == 1


def test_claim_and_late_done_cannot_both_win():
    task = create()
    claim("Bina")
    at("09:01:00")
    start = Barrier(2, timeout=10)

    def send(path, worker):
        start.wait()
        return client.post("tasks/" + path, json={"worker_id": worker})

    with ThreadPoolExecutor(2) as pool:
        done = pool.submit(send, task + "/complete", "Bina")
        next_pick = pool.submit(send, "claim", "Anil")
    final = call("tasks/" + task)
    if done.result().status_code == 200:
        assert next_pick.result().status_code == 204
        assert final["status"] == "DONE" and final["claimed_by"] == "Bina"
    else:
        assert done.result().status_code == 409
        assert done.result().json()["message"] == "NOT_YOUR_TASK"
        assert next_pick.result().status_code == 200
        assert final["status"] == "CLAIMED" and final["claimed_by"] == "Anil"


def test_only_one_simultaneous_confirmation():
    task = escalate()
    reply = call("assistant/ask", message="requeue everything that failed for an empty shelf")
    start = Barrier(2, timeout=10)

    def confirm():
        start.wait()
        return client.post("assistant/confirm", json={"log_id": reply["log_id"], "task_ids": [task]})

    with ThreadPoolExecutor(2) as pool:
        results = [pool.submit(confirm) for _ in range(2)]
    assert sorted(r.result().status_code for r in results) == [200, 409]
    log = call("assistant/log")[0]
    assert log["proposed_ids"] == log["confirmed_ids"] == [task]
    assert call("tasks/" + task)["attempts"] == 0
