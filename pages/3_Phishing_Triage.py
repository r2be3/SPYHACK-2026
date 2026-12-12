# pages/3_Phishing_Triage.py — opens from the sidebar of:  streamlit run app.py
"""NCSC Problem Book CC4: make phishing a thing of the past.

The computer triages every message before the user sees it, explains why, and only
asks a human when it is unsure.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from src.spyhack.tools.ioc import to_stix_bundle  # noqa: E402
from src.spyhack.tools.phish import analyse_email  # noqa: E402

st.set_page_config(page_title="Phishing Triage", page_icon="🎣", layout="wide")
st.title("🎣 Phishing Triage — NCSC Problem Book CC4")
st.caption('"We shouldn\'t expect a user to be able to detect a suspicious message when a computer can\'t." '
           "— NCSC research problem book, CC4. This tool moves that burden from the user to the computer.")

SAMPLES = sorted((ROOT / "data" / "phish_samples").glob("*.eml"))
VERDICT_STYLE = {"QUARANTINE": st.error, "HUMAN REVIEW": st.warning, "DELIVER": st.success}
VERDICT_ICON = {"QUARANTINE": "⛔", "HUMAN REVIEW": "🟠", "DELIVER": "✅"}

with st.sidebar:
    st.subheader("Protected domains")
    prot_text = st.text_area("Domains we own or trust (one per line)",
                             "northbridge-uni.example\npaypal.com\nmicrosoft.com\nhmrc.gov.uk", height=120)
    protected = [p.strip() for p in prot_text.splitlines() if p.strip()]
    st.caption("Lookalikes of these (typos, homoglyphs, brand-in-subdomain) are flagged.")

tab_one, tab_batch, tab_how = st.tabs(["📨 Single email", "📥 Mailbox triage", "⚙️ How it works"])

# ------------------------------------------------------------------ single email
with tab_one:
    c1, c2 = st.columns([3, 1])
    with c2:
        pick = st.selectbox("Load a SYNTHETIC sample", ["—"] + [p.name for p in SAMPLES])
        if pick != "—" and st.session_state.get("_last_pick") != pick:
            st.session_state["eml_text"] = (ROOT / "data" / "phish_samples" / pick).read_text()
            st.session_state["_last_pick"] = pick
        up = st.file_uploader("…or upload a .eml", type=["eml", "txt"])
        if up is not None:
            st.session_state["eml_text"] = up.read().decode("utf-8", errors="replace")
    with c1:
        raw = st.text_area("Raw email (headers + body)", key="eml_text", height=220,
                           placeholder="In Outlook/Gmail: 'Show original' / 'View source', then paste here.")

    if not raw.strip():
        st.info("Pick a synthetic sample or paste a raw email to start.")
    else:
        r = analyse_email(raw, protected)
        VERDICT_STYLE[r.verdict](f"{VERDICT_ICON[r.verdict]} **{r.verdict}** — {r.action}")
        st.markdown(r.bluf())

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Phishing likelihood", f"{r.score}%")
        m2.metric("PHIA yardstick", r.phia)
        m3.metric("Signals fired", len(r.signals))
        m4.metric("Links / attachments", f"{len(r.links)} / {len(r.attachments)}")

        st.subheader("Why? (every signal is explainable)")
        if r.signals:
            sdf = pd.DataFrame([{"signal": s.title, "category": s.category, "weight": s.weight,
                                 "ATT&CK": s.attack, "evidence": s.evidence} for s in r.signals])
            st.dataframe(sdf.sort_values("weight", ascending=False), width="stretch", hide_index=True)
        else:
            st.write("No suspicious signals.")

        with st.expander("Links found (href vs what the user sees)"):
            if r.links:
                st.dataframe(pd.DataFrame(r.links), width="stretch", hide_index=True)
            else:
                st.write("None.")
        with st.expander("Key headers"):
            st.json(r.headers)

        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Intelligence brief (Markdown)", r.brief_markdown(), "phish_brief.md", "text/markdown")
        d2.download_button("⬇️ IOCs as STIX 2.1", json.dumps(to_stix_bundle(r.iocs, "Phishing triage"), indent=2),
                           "phish_iocs_stix.json", "application/json")

# ------------------------------------------------------------------ batch
with tab_batch:
    st.write("Triage a whole inbox at once: what would the user actually have had to judge?")
    ups = st.file_uploader("Upload several .eml files (or use the synthetic set)", type=["eml"],
                           accept_multiple_files=True, key="batch")
    items = [(u.name, u.read().decode("utf-8", errors="replace")) for u in ups] if ups else \
            [(p.name, p.read_text()) for p in SAMPLES]
    rows = []
    for name, text in items:
        r = analyse_email(text, protected)
        top = max(r.signals, key=lambda s: s.weight).title if r.signals else "—"
        rows.append({"file": name, "subject": r.subject, "score %": r.score, "PHIA": r.phia,
                     "verdict": r.verdict, "signals": len(r.signals), "top reason": top})
    bdf = pd.DataFrame(rows).sort_values("score %", ascending=False)

    n = len(bdf)
    q = int((bdf["verdict"] == "QUARANTINE").sum())
    h = int((bdf["verdict"] == "HUMAN REVIEW").sum())
    k1, k2, k3 = st.columns(3)
    k1.metric("Messages", n)
    k2.metric("Never reach the user", q)
    k3.metric("Sent to analyst, not user", h)
    st.markdown(f"**BLUF:** {q + h} of {n} messages are handled by the machine or an analyst; "
                f"the user is never asked to spot the phish.")

    fig = px.bar(bdf, x="score %", y="file", orientation="h", color="verdict",
                 color_discrete_map={"QUARANTINE": "#c0392b", "HUMAN REVIEW": "#e67e22", "DELIVER": "#27ae60"},
                 range_x=[0, 100])
    fig.add_vline(x=40, line_dash="dot")
    fig.add_vline(x=80, line_dash="dot")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=60 + 45 * n)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(bdf, width="stretch", hide_index=True)
    st.download_button("⬇️ Triage table (CSV)", bdf.to_csv(index=False), "triage.csv", "text/csv")

# ------------------------------------------------------------------ explainer
with tab_how:
    st.markdown("""
**Pipeline:** raw email → parse headers, body, links, attachments → ~20 transparent signals → combine → verdict.

| Signal family | Examples | ATT&CK |
|---|---|---|
| Sender | SPF/DKIM/DMARC fail, lookalike domain, display-name spoof, Reply-To mismatch | T1566, T1656 |
| Links | link text ≠ destination, raw IP, punycode, shortener, lookalike domain | T1566.002 |
| Attachments | double extension (`.pdf.iso`), risky types (`.iso`, `.lnk`, `.html`, macros) | T1566.001 |
| Language | urgency, credential requests, bank-detail change (BEC), gift cards, secrecy | T1598.003, T1656 |

**Scoring:** each signal has a weight *w* (0–100). Likelihood = 1 − ∏(1 − w/100) (noisy-OR), so
every signal can only raise suspicion and the analyst can see exactly how much each one added.
The result is stated on the **UK PHIA probability yardstick**.

**Decision bands:** ≥ 80% quarantine (user never sees it) · 40–80% human review (warning banner,
links disabled) · < 40% deliver.

**Limits:** heuristics only (no sandbox or reputation feeds); trusts the receiving server's
Authentication-Results header; a compromised genuine account passes sender checks, so content
signals must carry that case. All sample emails are **synthetic** (`.example` domains, RFC 5737 IPs).
""")
