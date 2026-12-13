import re

from app.dispatch import service as dispatch


def reason_matches(reason, keyword):
    words = re.findall(r"\w+", reason.casefold())
    wanted = re.findall(r"\w+", keyword.casefold())
    keywords = [word for word in wanted if word not in ("a", "an", "the", "is", "was")]
    return bool(keywords) and all(word in words for word in keywords)


def match_task(task, intent, worker, now):
    # Search sees expired claims as waiting without writing to the queue.
    view = dispatch.output(task)
    if view.status == "CLAIMED" and task.lease_expires_at <= now:
        view.status = "QUEUED"
        view.claimed_by = None
        view.lease_expires_at = None

    if intent.action == "requeue" and view.status != "NEEDS_SUPERVISOR":
        return None
    if intent.status and view.status != intent.status:
        return None
    if intent.task_id and view.task_id != intent.task_id:
        return None
    if intent.order_id and view.order_id != intent.order_id:
        return None
    if intent.location and task.location.strip().casefold() != intent.location.casefold():
        return None
    if intent.priority and view.priority != intent.priority:
        return None

    expired = view.status == "QUEUED" and task.last_worker_id is not None
    delayed = view.status == "QUEUED" and task.available_at > now
    conditions = {
        "expired": expired,
        "delayed": delayed,
        "ready": view.status == "QUEUED" and not delayed,
        "failed": task.attempts > 0,
        "stuck": expired or view.status in ("CLAIMED", "NEEDS_SUPERVISOR"),
    }
    if intent.condition and not conditions[intent.condition]:
        return None
    if intent.reason_keyword and not reason_matches(task.last_fail_reason or "", intent.reason_keyword):
        return None
    if worker:
        picker = task.last_worker_id
        if view.status == "NEEDS_SUPERVISOR" or intent.condition == "failed":
            picker = task.last_failed_by
        if picker != worker:
            return None

    match = view.model_dump(mode="json")
    if view.attempts:
        match["reason"] = task.last_fail_reason
    if expired:
        match["expired_picker"] = task.last_worker_id
    if delayed:
        match["delayed"] = True
    return match


def describe(matches):
    if not matches:
        return "No matching tasks. Count is 0."
    labels = {"QUEUED": "waiting", "CLAIMED": "claimed", "DONE": "done",
              "NEEDS_SUPERVISOR": "needing a supervisor"}
    counts = []
    for status, label in labels.items():
        count = sum(task["status"] == status for task in matches)
        if count:
            counts.append(f"{count} {label}")
    if len(matches) == 1:
        task = matches[0]
        answer = f"1 matching task. Task {task['task_id']} for order {task['order_id']} is {labels[task['status']]}."
        answer += f" Location {task['location']}. Failed attempts so far {task['attempts']}."
        if task["claimed_by"]:
            answer += " Picker ID " + task["claimed_by"] + "."
        return answer
    return f"{len(matches)} tasks in total. " + ", ".join(counts) + "."
