# tests/test_pages.py — headless render check of every Streamlit page
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "app.py", *sorted((ROOT / "pages").glob("*.py"))]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_page_renders(page):
    at = AppTest.from_file(str(page), default_timeout=30).run()
    assert not at.exception, at.exception


def test_ioc_page_with_sample():
    at = AppTest.from_file(str(ROOT / "pages" / "1_IOC_Extractor.py"), default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert any("Found" in s.value for s in at.subheader)


def test_cipher_page_with_example():
    at = AppTest.from_file(str(ROOT / "pages" / "2_Cipher_Solver.py"), default_timeout=30).run()
    at.selectbox[0].select("Base64 → ROT13 (layered)").run()
    assert not at.exception
    assert "Meet the agent at dawn" in at.code[0].value
