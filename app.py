# app.py — run with:  streamlit run app.py
"""Team Chaos — SpyHack 2026 demo app skeleton.

Vertical slice: input -> analysis -> visible output.
Replace the placeholder analysis once the challenge brief is known.
"""
import plotly.express as px
import streamlit as st

from src.spyhack import config
from src.spyhack.data import list_data_files, load_table

st.set_page_config(page_title="Team Chaos — SpyHack 2026", page_icon="🕵️", layout="wide")

# ---- Sidebar: status ---------------------------------------------------------
with st.sidebar:
    st.header("Status")
    st.write("API key:", "✅ set" if config.has_api_key() else "⚪ not set")
    st.write("Mode:", "📴 offline" if config.OFFLINE_MODE else "🌐 online")
    st.caption("AI use is disclosed in the README.")

st.title("🕵️ Team Chaos — SpyHack 2026")
st.markdown("**BLUF:** _One-sentence bottom line goes here once the challenge is known._")

# ---- 1. Input ----------------------------------------------------------------
st.subheader("1. Input")
files = list_data_files()
source = st.radio("Data source", ["Offline file", "Upload"], horizontal=True)
df = None
if source == "Offline file":
    if files:
        chosen = st.selectbox("File in data/", files, format_func=lambda p: p.name)
        df = load_table(chosen)
    else:
        st.info("No files in data/ yet.")
else:
    up = st.file_uploader("Upload CSV", type=["csv"])
    if up is not None:
        import pandas as pd

        df = pd.read_csv(up)

# ---- 2. Analysis (placeholder) -----------------------------------------------
st.subheader("2. Analysis")
if df is None:
    st.stop()
st.dataframe(df, width="stretch")

# ---- 3. Output ---------------------------------------------------------------
st.subheader("3. Output")
cat_cols = [c for c in df.columns if df[c].dtype == "object" and df[c].nunique() <= 30]
if cat_cols:
    col = st.selectbox("Count by column", cat_cols)
    counts = df[col].value_counts().reset_index()
    counts.columns = [col, "count"]
    st.plotly_chart(px.bar(counts, x=col, y="count"), width="stretch")
else:
    st.write(f"{len(df)} rows loaded.")
