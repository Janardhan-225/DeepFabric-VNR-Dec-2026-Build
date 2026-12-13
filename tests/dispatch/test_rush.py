from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from .helpers import call, client, create


def rush(workers, creates=0):
    count = len(workers) + creates
    start = Barrier(count, timeout=20)

    def run(i):
        start.wait()
        if i >= len(workers):
            create()
            return
        return client.post("tasks/claim", json={"worker_id": workers[i]})

    with ThreadPoolExecutor(count) as pool:
        results = list(pool.map(run, range(count)))
    return results[:len(workers)]


def check_claims(results):
    ids = set()
    workers = set()
    for response in results:
        if response.status_code == 204:
            assert response.content == b""
            continue
        assert response.status_code == 200, response.text
        task = response.json()["data"]
        assert task["task_id"] not in ids
        assert task["claimed_by"] not in workers
        ids.add(task["task_id"])
        workers.add(task["claimed_by"])
    assert ids == {t["task_id"] for t in call("tasks?status=CLAIMED")}
    return len(ids)


def test_thirty_tasks():
    for _ in range(30):
        create()
    assert check_claims(rush(list(map(str, range(40))))) == 30


def test_overlapping_creates():
    check_claims(rush(list(map(str, range(40))), creates=40))
    assert len(call("tasks")) == 40


def test_same_worker():
    for _ in range(20):
        create()
    results = rush(["A"] * 20)
    assert sum(r.status_code == 200 for r in results) == 1
    for response in results:
        if response.status_code != 200:
            assert response.status_code == 409
            assert response.json() == {"statusCode": 409, "message": "ALREADY_HOLDING_TASK"}
    assert len(call("tasks?status=CLAIMED")) == 1
