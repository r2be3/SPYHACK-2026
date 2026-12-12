# src/spyhack/llm.py
"""AI layer for the Intel Cycle Desk: Gemini first, Claude as an alternative.

Every function returns None when there is no key, OFFLINE_MODE=1, or the call fails,
so the page falls back to cached/offline results and the demo never depends on wifi.
Keys come from .env and are never printed.

Self-test (needs a key):  python -m src.spyhack.llm
"""
from __future__ import annotations

import json

from src.spyhack import config

_SYSTEM = (
    "You are an intelligence analyst's assistant at a UK hackathon working on a SYNTHETIC exercise. "
    "Be precise and sceptical. Never invent facts that are not in the text you are given. "
    "Use UK intelligence tradecraft: Admiralty Code, PHIA Probability Yardstick, Analysis of Competing Hypotheses."
)
# Tried in order if the configured Gemini model name is not found (names change often).
_GEMINI_FALLBACK_MODELS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite",
                          "gemini-flash-latest"]
_working_model: str | None = None


def provider() -> str | None:
    if config.OFFLINE_MODE:
        return None
    if config.has_gemini_key():
        return "Gemini"
    if config._real(config.ANTHROPIC_API_KEY):
        return "Claude"
    return None


def available() -> bool:
    return provider() is not None


def _strip_additional(schema):
    """Gemini's schema support is narrower than Claude's: drop additionalProperties."""
    if isinstance(schema, dict):
        return {k: _strip_additional(v) for k, v in schema.items() if k != "additionalProperties"}
    if isinstance(schema, list):
        return [_strip_additional(v) for v in schema]
    return schema


def _ask_gemini(prompt: str, schema: dict) -> dict | None:
    global _working_model
    from google import genai
    from google.genai import errors, types

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    cfg = types.GenerateContentConfig(system_instruction=_SYSTEM, response_mime_type="application/json",
                                      response_json_schema=_strip_additional(schema))
    models = [_working_model] if _working_model else \
        [config.GEMINI_MODEL] + [m for m in _GEMINI_FALLBACK_MODELS if m != config.GEMINI_MODEL]
    for model in models:
        try:
            resp = client.models.generate_content(model=model, contents=prompt, config=cfg)
        except errors.APIError as e:
            # 404 = model name not available; 429/500/503 = busy or overloaded. Try the next model.
            if getattr(e, "code", None) in (404, 429, 500, 503):
                print(f"[llm] Gemini model {model} unavailable ({e.code}), trying next")
                if _working_model:          # the remembered model went busy: retry with the full chain
                    _working_model = None
                    return _ask_gemini(prompt, schema)
                if model != models[-1]:
                    continue
            raise
        _working_model = model
        return json.loads(resp.text)
    return None


def _ask_claude(prompt: str, schema: dict, max_tokens: int) -> dict | None:
    import anthropic

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=90.0)
    resp = client.beta.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=max_tokens,
        system=_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
        # If a safety classifier declines, retry server-side on Anthropic's recommended model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        return None
    return json.loads(next(b.text for b in resp.content if b.type == "text"))


def _ask_json(prompt: str, schema: dict, max_tokens: int = 8000) -> dict | None:
    p = provider()
    if p is None:
        return None
    try:
        return _ask_gemini(prompt, schema) if p == "Gemini" else _ask_claude(prompt, schema, max_tokens)
    except Exception as e:  # noqa: BLE001 - any failure means "use the offline path"
        print(f"[llm] {p} call failed, using offline fallback: {type(e).__name__}: {str(e)[:200]}")
        return None


def _obj(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or list(props), "additionalProperties": False}


_STR = {"type": "string"}


def decompose_requirement(question: str, claim_keys: dict[str, str]) -> dict | None:
    """Direction: turn a question into Priority Intelligence Requirements."""
    schema = _obj({"pirs": {"type": "array", "items": _obj({
        "id": _STR, "question": _STR,
        "indicators": {"type": "array", "items": _STR},
        "collection": {"type": "array", "items": _STR},
        "claim_keys": {"type": "array", "items": {"type": "string", "enum": list(claim_keys)}},
    })}})
    prompt = (
        f"Intelligence requirement from the customer:\n{question}\n\n"
        "Break it into 3-6 Priority Intelligence Requirements (ids PIR1, PIR2, ...). For each give observable "
        "indicators, realistic collection sources, and which of these tracked claim keys would answer it:\n"
        + json.dumps(claim_keys, indent=1)
    )
    return _ask_json(prompt, schema)


def analyse_source(text: str, origin_note: str, hypotheses: dict[str, str], claim_keys: dict[str, str]) -> dict | None:
    """Collection + processing + analysis for one new source pasted by the analyst."""
    schema = _obj({
        "title": _STR,
        "origin": {"type": "string", "enum": ["official_log", "law_enforcement", "vendor_statement",
                                               "threat_intel_vendor", "internal_artefact", "email_artefact",
                                               "news_outlet", "social_media_named", "social_media_anonymous",
                                               "social_media_new_account", "unknown"]},
        "event_time": _STR,
        "event": _STR,
        "entities": {"type": "array", "items": _STR},
        "claims": {"type": "array", "items": _obj({"key": {"type": "string", "enum": list(claim_keys)}, "value": _STR})},
        "ach": {"type": "array", "items": _obj({"hypothesis": {"type": "string", "enum": list(hypotheses)},
                                                "rating": {"type": "string", "enum": ["C", "I", "N"]},
                                                "reason": _STR})},
        "manipulation_techniques": {"type": "array", "items": _obj({"technique": _STR, "quote": _STR})},
    })
    prompt = (
        f"New source text:\n<<<\n{text}\n>>>\nWhere it came from: {origin_note or 'not stated'}\n\n"
        "1) Give a short title and pick the origin type. 2) event_time as ISO 'YYYY-MM-DDTHH:MM' if stated, else ''. "
        "3) One-line event summary. 4) Named entities (people, orgs, accounts, places, files). "
        "5) Claims ONLY for these keys, values short and lowercase where possible, matching formats like '02:10', "
        "'no', 'vendor_maint', '203.0.113.45':\n" + json.dumps(claim_keys, indent=1) +
        "\n6) For each hypothesis rate the source C (consistent), I (inconsistent) or N (neutral) with a short reason:\n"
        + json.dumps(hypotheses, indent=1) +
        "\n7) List any disinformation or manipulation techniques (e.g. false urgency, fake authority, "
        "emotional appeal, cover-up framing) with the exact short quote; empty list if none."
    )
    out = _ask_json(prompt, schema)
    if out:
        out["claims"] = {c["key"]: c["value"] for c in out["claims"]}
        out["ach_reasons"] = {r["hypothesis"]: r["reason"] for r in out["ach"]}
        out["ach"] = {r["hypothesis"]: r["rating"] for r in out["ach"]}
    return out


def polish_report(markdown: str) -> str | None:
    """Dissemination: tighten the auto-generated report without changing any judgement."""
    schema = _obj({"report_markdown": _STR})
    prompt = (
        "Rewrite this intelligence assessment so it reads like a professional UK assessment for a senior "
        "decision-maker. Keep the BLUF first, keep every probability word, number, source id and Admiralty "
        "grade exactly as given, add nothing that is not in the text, keep it under 450 words, Markdown.\n\n"
        + markdown
    )
    out = _ask_json(prompt, schema)
    return out["report_markdown"] if out else None


if __name__ == "__main__":
    print("AI provider:", provider() or "none (offline)")
    if available():
        r = decompose_requirement("Who disrupted the port cranes and will it happen again?",
                                  {"outage_start": "Time the cranes stopped", "arrests": "Any arrests"})
        print(json.dumps(r, indent=1) if r else "No result (see error above).")
