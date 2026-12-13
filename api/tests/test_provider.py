from unittest.mock import Mock
import httpx
import pytest

from app.assistant import provider
from app.core.responses import ApiError


@pytest.mark.parametrize("failure", [httpx.ReadTimeout("timeout"), None])
def test_provider_unavailable(monkeypatch, failure):
    monkeypatch.setattr(provider.settings, "ai_provider", "openai")
    monkeypatch.setattr(provider.settings, "ai_api_key", "test")
    monkeypatch.setattr(provider.settings, "ai_model", "test")
    post = Mock(side_effect=failure)
    post.return_value.json.return_value = {"choices": [{"message": {"content": "{}"}}]}
    monkeypatch.setattr(httpx, "post", post)
    with pytest.raises(ApiError) as error:
        provider.parse("anything stuck with Bina?")
    assert error.value.code == "ASSISTANT_UNAVAILABLE"
    post.assert_called_once()
