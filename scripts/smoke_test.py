# scripts/smoke_test.py — run with:  python scripts/smoke_test.py
"""Headless check that the app starts and renders without errors."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

app = Path(__file__).resolve().parents[1] / "app.py"
at = AppTest.from_file(str(app), default_timeout=30).run()
assert not at.exception, at.exception
print("OK: app rendered. Title:", at.title[0].value)
