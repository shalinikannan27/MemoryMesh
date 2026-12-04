import pytest

from core.gemini import GeminiUnavailableError, generate_with_fallback


class RateLimitError(Exception):
    code = 503


class FakeModels:
    def __init__(self):
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs["model"])
        if kwargs["model"] == "primary":
            raise RateLimitError("temporarily unavailable")
        return type("Response", (), {"text": "ok"})()


class FakeClient:
    def __init__(self):
        self.models = FakeModels()


def test_retries_primary_then_uses_fallback(monkeypatch):
    client = FakeClient()
    delays = []
    monkeypatch.setenv("GEMINI_MODEL", "primary")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "fallback")
    monkeypatch.setattr("core.gemini.time.sleep", delays.append)

    response = generate_with_fallback(client, contents="question")

    assert response.text == "ok"
    assert client.models.calls == ["primary"] * 4 + ["fallback"]
    assert delays == [0.25, 0.5, 1.0]


def test_raises_friendly_error_after_fallback_fails(monkeypatch):
    class AlwaysUnavailable:
        code = 429

    class FailingModels:
        def generate_content(self, **kwargs):
            raise AlwaysUnavailable()

    class FailingClient:
        models = FailingModels()

    monkeypatch.setenv("GEMINI_MODEL", "primary")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "fallback")
    monkeypatch.setattr("core.gemini.time.sleep", lambda _delay: None)

    with pytest.raises(GeminiUnavailableError, match="temporarily unavailable"):
        generate_with_fallback(FailingClient(), contents="question")