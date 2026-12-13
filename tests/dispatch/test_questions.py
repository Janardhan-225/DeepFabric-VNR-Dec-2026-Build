from .helpers import act, at, call, claim, create, escalate
from .test_assistant import ask


def test_questions_use_current_data_and_combine_filters():
    done = create("88001")
    claim("Bina")
    act(done, "complete", "Bina")
    held = create("88002")
    claim("Anil")
    urgent = call("tasks", 201, order_id="88003", location="B-14", priority="URGENT")["task_id"]
    normal = create("88004")
    before = call("tasks")
    questions = {
        "how many tasks are in waiting stage": [urgent, normal],
        "How many tasks has Bina completed?": [done],
        "Show urgent tasks at B-14": [urgent],
        "Which tasks are assigned to Anil?": [held],
        "Who claimed task " + held + "?": [held],
        "What is the status of order 88001?": [done],
        "Which tasks are ready?": [urgent, normal],
        "How many normal tasks are waiting?": [normal],
        "How many tasks are in progress?": [held],
        "Tasks completed": [done],
        "What tasks does Anil have?": [held],
        "Where is order 88003?": [urgent],
        "Show tasks for order 88001": [done],
        "Show all tasks": [done, held, urgent, normal],
    }
    for message, ids in questions.items():
        result = ask(message)
        assert [t["task_id"] for t in result["matches"]] == ids, (message, result)
        assert str(len(ids)) in result["answer"]
        assert not result["proposed_task_ids"]
    assert "Anil" in ask("Who claimed task " + held + "?")["answer"]
    assert call("tasks") == before


def test_failed_delayed_and_expired_are_distinct():
    first = create()
    claim()
    act(first, "fail", reason="damaged")
    assert ask("Show delayed tasks")["matches"][0]["delayed"]
    assert ask("Show failed tasks")["matches"][0]["reason"] == "damaged"
    at("09:00:30")
    claim("Bina")
    at("09:01:30")
    assert ask("Show expired claims")["matches"][0]["expired_picker"] == "Bina"
    assert ask("Show delayed tasks")["matches"] == []


def test_unknown_filters_are_not_ignored():
    task = escalate()
    for message in ["Show all tasks yesterday", "requeue task 1 or 2", "how much does rice cost?"]:
        result = ask(message)
        assert "Unsupported" in result["answer"]
        assert result["proposed_task_ids"] == result["matches"] == []
    assert ask("Requeue task " + task)["proposed_task_ids"] == [task]
    assert call("tasks/" + task)["status"] == "NEEDS_SUPERVISOR"
