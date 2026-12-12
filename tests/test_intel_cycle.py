# tests/test_intel_cycle.py — intel cycle engine + page
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.spyhack.tools import intel_cycle as ic

ROOT = Path(__file__).resolve().parents[1]
SC = ic.load_scenario()


def test_amplified_rumour_is_one_voice_and_improbable():
    grades = ic.grade_sources(SC["sources"])
    assert grades["S4"].echoes == ["S3", "S5"]
    for sid in ("S3", "S4", "S5"):
        assert grades[sid].credibility == 5
    assert grades["S1"].code == "A1"


def test_cipher_note_is_decoded():
    p = ic.process_source(next(s for s in SC["sources"] if s["id"] == "S8"))
    assert p["decoded"][0]["decoded"].startswith("PHASE TWO")


def test_late_report_raises_confidence_and_closes_gap():
    _, _, before, _, pirs = ic.run_all(SC, SC["sources"])
    after_src = SC["sources"] + SC["late_sources"]
    _, _, after, _, _ = ic.run_all(SC, after_src)
    assert before.leading == after.leading == "H1"
    assert after.probabilities["H1"] > before.probabilities["H1"] + 0.15
    st_before = {r["id"]: r["status"] for r in ic.pir_status(pirs, SC["sources"])}
    st_after = {r["id"]: r["status"] for r in ic.pir_status(pirs, after_src)}
    assert st_before["PIR2"] == "GAP" and st_after["PIR2"] == "Answered"


def test_override_changes_grade():
    g = ic.grade_sources(SC["sources"], {"S6": {"reliability": "E", "credibility": 5}})
    assert g["S6"].code == "E5" and g["S6"].overridden


def test_page_ingest_late_report():
    at = AppTest.from_file(str(ROOT / "side_challenges" / "app.py"), default_timeout=60).run()
    assert not at.exception, at.exception
    at.sidebar.radio[0].set_value("VIII · New intelligence").run()
    btn = next(b for b in at.button if "Ingest late report" in b.label)
    btn.click().run()
    assert not at.exception, at.exception
    assert len(at.session_state.sources) == 9
    assert at.session_state.changelog


def test_verify_flags_rumour_and_trusts_log():
    srcs = SC["sources"]
    g = ic.grade_sources(srcs)
    assert ic.verify_source("S3", srcs, g)["verdict"] == "LIKELY FALSE OR MISLEADING"
    assert ic.verify_source("S1", srcs, g)["verdict"] == "LIKELY RELIABLE"
    assert ic.verify_source("S7", srcs, g)["verdict"].startswith("UNVERIFIED")
    assert "02:10" in ic.public_correction("S3", srcs, g)


def test_manipulation_markers():
    names = {m["technique"] for m in ic.manipulation_markers("BREAKING!! insiders say SHARE NOW, they are covering it up")}
    assert {"Urgency", "Share request", "Cover-up / conspiracy framing", "Vague insider authority"} <= names


def test_page_verify_tab_offline_paste():
    at = AppTest.from_file(str(ROOT / "side_challenges" / "app.py"), default_timeout=60).run()
    at.sidebar.radio[0].set_value("III · Rumour check").run()
    at.text_area(key="vtxt").input("URGENT!! insiders say Terminal 5 is next, SHARE before it is deleted").run()
    next(b for b in at.button if b.label == "Verify").click().run()
    assert not at.exception, at.exception
    assert at.session_state.verify_pick == "P1"
    # the late report button must still be available after a paste
    at.sidebar.radio[0].set_value("VIII · New intelligence").run()
    assert any("Ingest late report S9" in b.label for b in at.button)


def test_every_chapter_renders_and_page_turns():
    at = AppTest.from_file(str(ROOT / "side_challenges" / "app.py"), default_timeout=60).run()
    labels = at.sidebar.radio[0].options
    assert len(labels) == 8
    for lab in labels:
        at.sidebar.radio[0].set_value(lab).run()
        assert not at.exception, (lab, at.exception)
    at.sidebar.radio[0].set_value(labels[0]).run()
    next(b for b in at.button if b.label.endswith("→")).click().run()
    assert at.session_state.page_label == labels[1]


def test_deception_cost_rises_with_late_report():
    before = ic.stress_test(SC["hypotheses"], SC["sources"], ic.grade_sources(SC["sources"]))
    srcs = SC["sources"] + SC["late_sources"]
    after = ic.stress_test(SC["hypotheses"], srcs, ic.grade_sources(srcs))
    assert before["deception_cost"]["k"] == 4 and after["deception_cost"]["k"] == 5
    assert after["per_source"][0]["id"] == "S9"   # most load-bearing after it arrives


def test_second_case_lantern_runs_end_to_end():
    cases = ic.list_scenarios()
    assert list(cases)[0].startswith("Operation GANTRY") and len(cases) >= 2
    sc = ic.load_scenario(cases["Operation LANTERN (synthetic)"])
    _, processed, before, flags, _ = ic.run_all(sc, sc["sources"])
    _, _, after, _, _ = ic.run_all(sc, sc["sources"] + sc["late_sources"])
    assert before.leading == after.leading == "H1"
    assert after.probabilities["H1"] > before.probabilities["H1"] + 0.1
    assert any("WAVE TWO" in d["decoded"] for p in processed.values() for d in p["decoded"])
    g = ic.grade_sources(sc["sources"])
    assert ic.verify_source("S3", sc["sources"], g)["verdict"] == "LIKELY FALSE OR MISLEADING"
    assert "Kestrelford" in ic.build_report(sc, sc["sources"], g, before, sc["cached_direction"]["pirs"], flags, processed) \
        or "alert" in ic.build_report(sc, sc["sources"], g, before, sc["cached_direction"]["pirs"], flags, processed)


def test_page_switch_case_resets_analysis():
    at = AppTest.from_file(str(ROOT / "side_challenges" / "app.py"), default_timeout=60).run()
    at.sidebar.selectbox[0].set_value("Operation LANTERN (synthetic)").run()
    assert not at.exception, at.exception
    assert any("alerts_ops" in s["text"] for s in at.session_state.sources)
    at.sidebar.radio[0].set_value("VIII · New intelligence").run()
    next(b for b in at.button if "Ingest late report" in b.label).click().run()
    assert not at.exception, at.exception
    assert len(at.session_state.sources) == 9
