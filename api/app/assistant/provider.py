import httpx
from pydantic import ValidationError

from app.assistant.mock import mock
from app.assistant.schemas import Intent
from app.core.config import settings
from app.core.responses import ApiError


def parse(message):
    if settings.ai_provider == "mock":
        return mock(message)
    if settings.ai_provider != "openai" or not settings.ai_api_key or not settings.ai_model:
        raise ApiError(503, "ASSISTANT_UNAVAILABLE")

    prompt = (
        "Return only a JSON object with action (find, requeue or unsupported), "
        "task_id, order_id, priority (URGENT or NORMAL), condition (failed, expired, "
        "stuck, delayed or ready), worker_id, status (QUEUED, CLAIMED, DONE, NEEDS_SUPERVISOR), reason_keyword, "
        "item_keyword and location. Include every field. Use null for absent filters. "
        "For stuck with a picker use find, worker_id and condition stuck. Preserve case of IDs. "
        "Keep item names separate from reasons. Only explicit requeue requests can "
        "use requeue. Other changes and unrelated requests are unsupported."
    )
    try:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer " + settings.ai_api_key},
            json={"model": settings.ai_model, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": prompt},
                               {"role": "user", "content": message}]},
            timeout=10,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return Intent.model_validate_json(content)
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, ValidationError):
        raise ApiError(503, "ASSISTANT_UNAVAILABLE") from None
