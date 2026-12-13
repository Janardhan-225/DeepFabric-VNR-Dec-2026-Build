import pytest
from .helpers import act, at, call, claim, create, escalate, reset


def ask(message):
    return call("assistant/ask", message=message)


def test_stuck_picker():
    failed = escalate("Bina")
    expired = create()
    claim("Bina")
    at("09:05:00")
    current = create(priority="URGENT")
    claim("Bina")
    create()
    before = call("tasks")
    result = ask("anything stuck with Bina?")
    assert [t["task_id"] for t in result["matches"]] == [failed, expired, current]
    assert result["proposed_task_ids"] == []
    assert call("tasks") == before
    assert "no tasks are recorded" in ask("anything stuck with Joe?")["answer"].lower()


def test_item_selection_and_confirmation():
    first = escalate()
    second = escalate(hour="10")
    other = escalate(reason="damaged", hour="11")
    before = call("tasks")
    result = ask("requeue all the rice tasks that failed for an empty shelf")
    assert result["needs_selection"] and result["proposed_task_ids"] == []
    assert "no item name" in result["answer"]
    assert [t["task_id"] for t in result["matches"]] == [first, second]
    assert call("tasks") == before
    log = result["log_id"]
    call("assistant/confirm", 400, "VALIDATION_ERROR", log_id=log, task_ids=[first, other])
    assert call("tasks") == before
    result = call("assistant/confirm", log_id=log, task_ids=[first])
    assert result["requeued_task_ids"] == [first]
    assert call("tasks/" + first)["attempts"] == 0
    assert call("tasks/" + second)["status"] == "NEEDS_SUPERVISOR"
    call("assistant/confirm", 409, "ALREADY_CONFIRMED", log_id=log, task_ids=[second])
    entry = call("assistant/log")[0]
    assert entry["confirmed_ids"] == [first]
    assert entry["created_at"] == entry["confirmed_at"] == "2026-12-12T11:03:00Z"
    reset()
    assert call("assistant/log") == []


def test_stale_proposal():
    message = "requeue everything that failed for an empty shelf"
    empty = ask(message)
    assert "No matching" in empty["answer"] and empty["proposed_task_ids"] == []
    task = escalate(reason="empty shelf")
    proposal = ask(message)
    assert proposal["proposed_task_ids"] == [task]
    call(f"tasks/{task}/requeue")
    result = call("assistant/confirm", log_id=proposal["log_id"], task_ids=[task])
    assert result == {"requeued_task_ids": [], "skipped_task_ids": [task]}


@pytest.mark.parametrize("message", ["delete all tasks", "mark it done", "weather tomorrow"])
def test_unsupported(message):
    result = ask(message)
    assert "unsupported" in result["answer"].lower()
    assert "find" in result["answer"] and "requeue" in result["answer"]
    assert result["matches"] == result["proposed_task_ids"] == []


@pytest.mark.parametrize("message", ["", "   ", "x" * 1001])
def test_invalid_message(message):
    call("assistant/ask", 400, "VALIDATION_ERROR", message=message)


def test_waiting_search_is_read_only():
    task = create()
    before = call("tasks")
    result = ask("Show waiting tasks")
    assert result["matches"] == before
    assert result["proposed_task_ids"] == []
    call("assistant/confirm", 400, "VALIDATION_ERROR", log_id=result["log_id"], task_ids=[task])
    assert call("tasks") == before


def test_clarify_empty_result_and_show_failure_reason():
    message = "Requeue rice tasks that failed for an empty shelf"
    assert "four failures" in ask(message)["answer"]
    task = escalate("Bina", "Shelf is empty")
    result = ask(message)
    assert result["needs_selection"] and not result["proposed_task_ids"]
    assert result["matches"][0]["reason"] == "Shelf is empty"
    assert "reason" not in call("tasks/" + task)
    assert call("assistant/log")[0]["proposed_ids"] == [task]


def test_bina_example_finds_lowercase_picker_after_expiry():
    first = create()
    claim("bina")
    at("09:01:00")
    second = create(priority="URGENT")
    claim("bina")
    result = ask("Anything stuck with Bina?")
    assert "bina" in result["answer"]
    assert [t["task_id"] for t in result["matches"]] == [first, second]
    assert result["proposed_task_ids"] == []
    act(second, "complete", "Bina", 409, "NOT_YOUR_TASK")


def test_similar_picker_names_are_never_merged():
    first = create()
    second = create()
    claim("bina")
    claim("Bina")
    for name, task in [("bina", first), ("Bina", second)]:
        result = ask("Anything stuck with " + name + "?")
        assert [t["task_id"] for t in result["matches"]] == [task]
    unclear = ask("Anything stuck with BINA?")
    assert unclear["matches"] == []
    assert "exact picker ID" in unclear["answer"]
