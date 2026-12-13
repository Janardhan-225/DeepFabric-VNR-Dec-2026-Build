"""Read supported filters in any order. Reject leftover words instead of guessing."""
import re

from app.assistant.schemas import Intent

STATUSES = {
    "QUEUED": r"waiting|queued|pending|in (?:the )?queue",
    "CLAIMED": r"claimed|assigned|in progress|active|working on",
    "DONE": r"done|completed|finished|complete",
    "NEEDS_SUPERVISOR": r"(?:needs?|needing|require|requiring|awaiting) (?:a )?supervisor(?: review)?|needs_supervisor",
}


def mock(message):
    text = " ".join(message.split()).rstrip("?.!")
    text = re.sub(r"^(?:can you |could you )?(?:please )?", "", text, flags=re.I)
    intent = Intent(action="unsupported", worker_id=None, status=None,
                    reason_keyword=None, item_keyword=None, location=None)
    if not text or re.search(r"\b(delete|remove|mark|cancel|except|not|or|yesterday|tomorrow)\b", text, re.I):
        return intent

    # Only explicit, fully understood requests may propose changes.
    requeue = re.fullmatch(
        r"requeue (?:everything|(?:all (?:the )?)?(?:([\w-]+) )?tasks)"
        r"(?: that failed (?:for|because of|due to) (?:an? )?(.+))?", text, re.I)
    if requeue and all(len(part or "") <= 255 for part in requeue.groups()):
        intent.action = "requeue"
        intent.status = "NEEDS_SUPERVISOR"
        intent.item_keyword, intent.reason_keyword = requeue.groups()
        return intent
    single = re.fullmatch(r"requeue task (?:id )?#?(\d{1,10})", text, re.I)
    if single:
        intent.action = "requeue"
        intent.status = "NEEDS_SUPERVISOR"
        intent.task_id = single[1]
        return intent

    text = re.sub(r"^who (?:is )?(?:holding|picking)\b", "claimed", text, flags=re.I)
    text = re.sub(r"^(?:where is|where's|what happened to|how many attempts (?:does|has)) (task|order) ", r"\1 ", text, flags=re.I)
    text = re.sub(r"^(?:show me|tell me|give me|how many|what are|what is|what's|what|list|find|show|get|count|who is|who|which)\s+", "", text, flags=re.I)
    text = re.sub(r"\b(?:is|are) in (?:the )?(?=waiting|claimed|done|queued|needs)", "", text, flags=re.I)
    text = re.sub(r"\b(empty shelf|shelf is empty)\b", "empty_shelf", text, flags=re.I)
    text = re.sub(r"\bassigned to\b", "claimed by", text, flags=re.I)
    text = re.sub(r"\b(?:has|did|does|is) ([\w.-]+) (?:completed?|finish(?:ed)?|done)\b", r"done by \1", text, flags=re.I)
    text = re.sub(r"\b(?:is|does) ([\w.-]+) (?:working on|holding|currently holding)\b", r"claimed by \1", text, flags=re.I)
    text = re.sub(r"\b(?:has|did) ([\w.-]+) (claimed|failed|finished)\b", r"\2 by \1", text, flags=re.I)
    text = re.sub(r"\b(?:for|of) (?=order |task #?\d)", "", text, flags=re.I)
    text = re.sub(r"^tasks? (?:does|has) ([\w.-]+)(?: have)?$", r"claimed by \1", text, flags=re.I)
    filters = {
        "task_id": r"\btask (?:id )?#?(\d{1,10})\b",
        "order_id": r"\border (?:id )?#?([\w-]+)",
        "location": r"\b(?:at (?:location |shelf )?|location |shelf )([\w-]+)",
    }
    for field, pattern in filters.items():
        found = re.search(pattern, text, re.I)
        if found:
            if len(found[1]) > 255:
                return intent
            setattr(intent, field, found[1])
            text = text[:found.start()] + " " + text[found.end():]

    reason = re.search(r"\b(?:failed (?:for|due to|because of) (?:an? )?(.+)|empty_shelf|damaged)\b", text, re.I)
    if reason:
        keyword = reason[1] or reason[0]
        if len(keyword) > 255:
            return intent
        intent.reason_keyword = keyword.replace("_", " ")
        intent.condition = "failed"
        text = text[:reason.start()] + " " + text[reason.end():]

    text = re.sub(r"^(?!tasks? |orders? |all |are |is )([\w.-]+) (completed|claimed|finished|failed)$", r"\2 tasks by \1", text, flags=re.I)
    for status, pattern in STATUSES.items():
        text, count = re.subn(r"\b(?:" + pattern + r")\b", " ", text, flags=re.I)
        if count:
            if intent.status:
                return intent
            intent.status = status
    for word in ("urgent", "normal", "failed", "expired", "stuck", "delayed", "ready"):
        text, count = re.subn(r"\b" + word + r"\b", " ", text, flags=re.I)
        if count:
            if word in ("urgent", "normal"):
                if intent.priority:
                    return intent
                intent.priority = word.upper()
            else:
                intent.condition = word

    text = re.sub(r"\b(?:tasks?|orders) have\b", "tasks", text, flags=re.I)
    worker = re.search(r"\b(?:by|for|with|picker|worker|assigned to) +(?:(?:picker|worker) )?([\w.-]+)\b", text, re.I)
    if not worker:
        worker = re.search(r"\b([\w.-]+)(?:['’]s| has| have| is working)\b", text, re.I)
    if worker and len(worker[1]) <= 255:
        intent.worker_id = worker[1]
        text = text[:worker.start()] + " " + text[worker.end():]

    remaining = re.sub(r"\b(?:all|the|of|a|are|is|there|in|stage|status|tasks?|orders|total|number|right now|currently|anything|that|have|been|priority|and|summary|overview|queue|claims?|leases?|now|did|does|to)\b", "", text, flags=re.I)
    if remaining.strip():
        return intent
    if any(intent.model_dump(exclude={"action"}).values()) or re.search(r"\b(tasks|orders|summary|overview|queue)\b", text, re.I):
        intent.action = "find"
    return intent
