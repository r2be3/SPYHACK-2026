# src/spyhack/config.py
"""Settings loaded from .env. Never print secret values."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"

load_dotenv(ROOT / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
OFFLINE_MODE = os.getenv("OFFLINE_MODE", "0") == "1"


def _real(key: str) -> bool:
    return bool(key) and not key.startswith("your-")


def has_gemini_key() -> bool:
    return _real(GEMINI_API_KEY)


def has_api_key() -> bool:
    """True if any real-looking AI key is set (does not reveal it)."""
    return _real(GEMINI_API_KEY) or _real(ANTHROPIC_API_KEY)


if __name__ == "__main__":
    print(f"Data dir:    {DATA_DIR} (exists={DATA_DIR.exists()})")
    print(f"Gemini key:  {has_gemini_key()}  model: {GEMINI_MODEL}")
    print(f"Claude key:  {_real(ANTHROPIC_API_KEY)}  model: {ANTHROPIC_MODEL}")
    print(f"Offline:     {OFFLINE_MODE}")
