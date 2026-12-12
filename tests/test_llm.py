# tests/test_llm.py — Gemini model fallback when a model is busy (no network: client is faked)
import json

from google.genai import errors

from src.spyhack import config, llm


class _Resp:
    text = json.dumps({"ok": True})


def test_busy_model_falls_back(monkeypatch):
    calls = []

    class FakeModels:
        def generate_content(self, model, contents, config):
            calls.append(model)
            if model == "gemini-3.8-flash":
                raise errors.ServerError(503, {"error": {"code": 503, "message": "busy", "status": "UNAVAILABLE"}})
            return _Resp()

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    import google.genai as genai
    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(config, "GEMINI_MODEL", "gemini-3.8-flash")
    monkeypatch.setattr(llm, "_working_model", None)
    assert llm._ask_gemini("hi", {"type": "object"}) == {"ok": True}
    assert calls == ["gemini-3.8-flash", "gemini-3.7-flash"]
    # remembered model goes busy later: chain is retried
    monkeypatch.setattr(llm, "_working_model", "gemini-3.8-flash")
    calls.clear()
    assert llm._ask_gemini("hi", {"type": "object"}) == {"ok": True}
    assert calls == ["gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.7-flash"]
