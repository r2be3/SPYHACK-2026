# tests/test_phish.py — run with:  python -m pytest -q
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.spyhack.tools.phish import analyse_email, lookalike, phia_term

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "data" / "phish_samples"
PROT = ["northbridge-uni.example"]


def score(name):
    return analyse_email((S / name).read_text(), PROT)


def test_lookalike():
    assert lookalike("northbrldge-uni.example", PROT) == "northbridge-uni.example"
    assert lookalike("northbridge-uni.example.verify-login.example", PROT) == "northbridge-uni.example"
    assert lookalike("www.northbridge-uni.example", PROT) is None
    assert lookalike("harbour-catering.example", PROT) is None


def test_phia():
    assert phia_term(0.02) == "remote chance"
    assert phia_term(0.5) == "a realistic possibility"
    assert phia_term(0.97) == "almost certain"


def test_samples_ranked_sensibly():
    phish = score("01_credential_phish_SYNTHETIC.eml")
    assert phish.verdict == "QUARANTINE"
    keys = {s.key for s in phish.signals}
    assert {"lookalike_sender", "link_text_mismatch", "dmarc_fail"} <= keys
    for f in ("02_bec_payment_change_SYNTHETIC.eml", "03_malware_attachment_SYNTHETIC.eml",
              "06_ceo_gift_cards_SYNTHETIC.eml"):
        assert score(f).verdict in {"QUARANTINE", "HUMAN REVIEW"}, f
    for f in ("04_newsletter_benign_SYNTHETIC.eml", "05_genuine_it_notice_SYNTHETIC.eml"):
        assert score(f).verdict == "DELIVER", f


def test_brief_has_bluf():
    md = score("01_credential_phish_SYNTHETIC.eml").brief_markdown()
    assert "BLUF" in md and "T1566.002" in md and "198[.]51[.]100[.]77" in md


def test_phish_page_with_sample():
    at = AppTest.from_file(str(ROOT / "pages" / "3_Phishing_Triage.py"), default_timeout=30).run()
    at.selectbox[0].select("01_credential_phish_SYNTHETIC.eml").run()
    assert not at.exception, at.exception
    assert any("QUARANTINE" in e.value for e in at.error)
