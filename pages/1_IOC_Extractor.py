# pages/1_IOC_Extractor.py — opens from the sidebar of:  streamlit run app.py
"""Paste a report / log / email -> get a clean, de-duplicated, defanged IOC table."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.spyhack.tools.ioc import IOC_TYPES, extract_iocs, refang, to_rows, to_stix_bundle  # noqa: E402

st.set_page_config(page_title="IOC Extractor", page_icon="🔎", layout="wide")
st.title("🔎 IOC Extractor")
st.caption("Pull IPs, domains, URLs, emails, hashes, CVEs and MITRE ATT&CK IDs out of any text. "
           "Handles defanged input (hxxp, [.], [at]).")

SAMPLE = ROOT / "data" / "sample_threat_report_SYNTHETIC.txt"

c1, c2 = st.columns([3, 1])
with c2:
    if st.button("Load SYNTHETIC sample report"):
        st.session_state["ioc_text"] = SAMPLE.read_text()
    up = st.file_uploader("…or upload a .txt / .log / .csv", type=["txt", "log", "csv", "md", "json"])
    if up is not None:
        st.session_state["ioc_text"] = up.read().decode("utf-8", errors="replace")
    show_defanged = st.toggle("Show defanged values", value=True)
with c1:
    text = st.text_area("Input text", key="ioc_text", height=260,
                        placeholder="Paste a threat report, email headers, logs…")

if not text.strip():
    st.info("Paste some text or load the synthetic sample to start.")
    st.stop()

iocs = extract_iocs(text)
rows = to_rows(iocs)
total = len(rows)

st.subheader(f"Found {total} unique indicators")
metric_cols = st.columns(len(IOC_TYPES))
for col, t in zip(metric_cols, IOC_TYPES):
    col.metric(t.upper() if t != "attack" else "ATT&CK", len(iocs[t]))

if total:
    df = pd.DataFrame(rows)
    chosen = st.multiselect("Filter types", IOC_TYPES, default=[t for t in IOC_TYPES if iocs[t]])
    view = df[df["type"].isin(chosen)]
    st.dataframe(view[["type", "defanged" if show_defanged else "value"]], width="stretch", hide_index=True)

    d1, d2, d3 = st.columns(3)
    d1.download_button("⬇️ CSV", df.to_csv(index=False), "iocs.csv", "text/csv")
    d2.download_button("⬇️ JSON", json.dumps(iocs, indent=2), "iocs.json", "application/json")
    d3.download_button("⬇️ STIX 2.1 bundle", json.dumps(to_stix_bundle(iocs), indent=2),
                       "iocs_stix.json", "application/json")

with st.expander("Refanged text (what the extractor actually parsed)"):
    st.code(refang(text), language=None)

st.caption("⚠️ Extraction is regex-based: review before blocking anything (human-in-the-loop). "
           "The sample report is synthetic; its IPs/domains are reserved documentation ranges.")
