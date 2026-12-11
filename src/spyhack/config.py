# src/spyhack/config.py
"""Settings loaded from .env. Never print secret values."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"

load_dotenv(ROOT / ".env")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
OFFLINE_MODE = os.getenv("OFFLINE_MODE", "0") == "1"


def has_api_key() -> bool:
    """True if a real-looking key is set (does not reveal it)."""
    return bool(ANTHROPIC_API_KEY) and not ANTHROPIC_API_KEY.startswith("your-")


if __name__ == "__main__":
    print(f"Data dir:   {DATA_DIR} (exists={DATA_DIR.exists()})")
    print(f"API key set: {has_api_key()}")
    print(f"Model:      {ANTHROPIC_MODEL}")
    print(f"Offline:    {OFFLINE_MODE}")
