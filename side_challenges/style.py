# side_challenges/style.py — visual layer for the Intel Cycle Desk (CSS + small HTML components)
"""Dark 'operations room' look: classification banner, hero, live cycle ribbon, KPI cards."""
from __future__ import annotations

import html

import streamlit as st

AMBER, CYAN, RED, GREEN, MUTED = "#F5B301", "#4FC3F7", "#EF5350", "#66BB6A", "#8A9BB8"

CSS = """
<style>
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1200px 500px at 85% -10%, rgba(245,179,1,.10), transparent 60%),
    radial-gradient(900px 500px at -10% 10%, rgba(79,195,247,.08), transparent 60%),
    repeating-linear-gradient(0deg, rgba(255,255,255,.018) 0 1px, transparent 1px 28px),
    repeating-linear-gradient(90deg, rgba(255,255,255,.018) 0 1px, transparent 1px 28px),
    #0A0F1C;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.6rem; max-width: 1300px; }
.cls-banner {
  position: fixed; top: 0; left: 0; right: 0; z-index: 999990; text-align: center;
  font: 600 11px/22px 'JetBrains Mono', monospace; letter-spacing: .25em;
  color: #0A0F1C; background: linear-gradient(90deg, #2E7D32, #43A047, #2E7D32);
}
.hero { display: flex; justify-content: space-between; align-items: flex-end; gap: 24px;
  border-bottom: 1px solid #22304A; padding-bottom: 14px; margin-bottom: 18px; }
.hero h1 { font-family: 'Space Grotesk', sans-serif; font-size: 2.6rem; margin: 0; letter-spacing: .02em;
  background: linear-gradient(90deg, #FFFFFF, #F5B301); -webkit-background-clip: text; color: transparent; }
.hero .kicker { font: 600 12px 'JetBrains Mono', monospace; color: #F5B301; letter-spacing: .3em; }
.hero .sub { color: #8A9BB8; margin-top: 4px; }
.badges { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.badge { font: 600 11px 'JetBrains Mono', monospace; padding: 6px 10px; border-radius: 999px;
  border: 1px solid #22304A; color: #E6EDF7; background: rgba(18,26,43,.8); white-space: nowrap; }
.badge.amber { border-color: rgba(245,179,1,.6); color: #F5B301; }
.badge.cyan { border-color: rgba(79,195,247,.6); color: #4FC3F7; }
.ribbon { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin: 6px 0 18px; }
.stage { position: relative; background: rgba(18,26,43,.85); border: 1px solid #22304A; border-radius: 12px;
  padding: 10px 12px; }
.stage:not(:last-child)::after { content: '›'; position: absolute; right: -10px; top: 50%;
  transform: translateY(-50%); color: #F5B301; font-size: 20px; }
.stage .n { font: 600 10px 'JetBrains Mono', monospace; color: #8A9BB8; letter-spacing: .2em; }
.stage .t { font-weight: 600; margin-top: 2px; }
.stage .v { font: 500 12px 'JetBrains Mono', monospace; color: #F5B301; margin-top: 4px; }
.stage.loop { border-color: rgba(245,179,1,.55); box-shadow: 0 0 18px rgba(245,179,1,.12) inset; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 14px; }
.kpi { background: linear-gradient(180deg, rgba(23,34,58,.9), rgba(18,26,43,.9)); border: 1px solid #22304A;
  border-left: 3px solid var(--c); border-radius: 12px; padding: 12px 16px; }
.kpi .l { color: #8A9BB8; font-size: 12px; text-transform: uppercase; letter-spacing: .12em; }
.kpi .v { font: 700 30px 'Space Grotesk', sans-serif; color: #FFFFFF; line-height: 1.2; }
.kpi .s { font: 500 12px 'JetBrains Mono', monospace; color: var(--c); }
.bluf { border: 1px solid rgba(245,179,1,.45); background: linear-gradient(90deg, rgba(245,179,1,.10), rgba(18,26,43,.6));
  border-radius: 12px; padding: 14px 18px; margin-bottom: 8px; }
.bluf .tag { font: 700 11px 'JetBrains Mono', monospace; color: #0A0F1C; background: #F5B301;
  padding: 3px 8px; border-radius: 4px; margin-right: 10px; letter-spacing: .15em; }
.bluf b { color: #F5B301; }
.bigcard { border-radius: 14px; padding: 18px 22px; border: 1px solid var(--c);
  background: linear-gradient(135deg, rgba(18,26,43,.95), rgba(10,15,28,.95)); box-shadow: 0 0 30px rgba(0,0,0,.25); }
.bigcard .l { font: 600 11px 'JetBrains Mono', monospace; color: var(--c); letter-spacing: .25em; }
.bigcard .v { font: 700 46px 'Space Grotesk', sans-serif; color: #FFFFFF; line-height: 1.1; }
.bigcard .d { color: #C9D4E5; margin-top: 6px; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid #22304A; }
.stTabs [data-baseweb="tab"] { background: rgba(18,26,43,.7); border: 1px solid #22304A; border-bottom: none;
  border-radius: 10px 10px 0 0; padding: 8px 14px; }
.stTabs [aria-selected="true"] { background: rgba(245,179,1,.12); border-color: rgba(245,179,1,.55); }
h2, h3 { letter-spacing: .01em; }
@media (max-width: 900px) { .ribbon { grid-template-columns: repeat(3, 1fr); } .kpis { grid-template-columns: repeat(2, 1fr); } }
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="cls-banner">UNCLASSIFIED // EXERCISE ONLY // SYNTHETIC DATA</div>',
                unsafe_allow_html=True)


def hero(ai_label: str):
    st.markdown(f"""
<div class="hero">
  <div>
    <div class="kicker">TEAM CHAOS · SPYHACK 2026</div>
    <h1>INTEL CYCLE DESK</h1>
    <div class="sub">From raw reporting to a decision-ready assessment, and from rumour to verified fact.</div>
  </div>
  <div class="badges">
    <span class="badge amber">INTELLIGENCE EVOLVED</span>
    <span class="badge cyan">NO TIME TO LIE</span>
    <span class="badge">{html.escape(ai_label)}</span>
  </div>
</div>""", unsafe_allow_html=True)


def ribbon(stages: list[tuple[str, str]]):
    cells = []
    for i, (title, value) in enumerate(stages, 1):
        cls = "stage loop" if i == len(stages) else "stage"
        cells.append(f'<div class="{cls}"><div class="n">STAGE {i}</div><div class="t">{html.escape(title)}</div>'
                     f'<div class="v">{html.escape(value)}</div></div>')
    st.markdown(f'<div class="ribbon">{"".join(cells)}</div>', unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str, str]]):
    """items: (label, value, subtext, colour)"""
    cells = "".join(f'<div class="kpi" style="--c:{c}"><div class="l">{html.escape(l)}</div>'
                    f'<div class="v">{html.escape(v)}</div><div class="s">{html.escape(s)}</div></div>'
                    for l, v, s, c in items)
    st.markdown(f'<div class="kpis">{cells}</div>', unsafe_allow_html=True)


def bluf(text_html: str):
    st.markdown(f'<div class="bluf"><span class="tag">BLUF</span>{text_html}</div>', unsafe_allow_html=True)


def bigcard(label: str, value: str, detail_html: str, colour: str):
    st.markdown(f'<div class="bigcard" style="--c:{colour}"><div class="l">{html.escape(label)}</div>'
                f'<div class="v">{html.escape(value)}</div><div class="d">{detail_html}</div></div>',
                unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(18,26,43,.55)",
                      font=dict(family="Inter, sans-serif", color="#E6EDF7"),
                      colorway=[AMBER, CYAN, RED, GREEN, "#AB47BC", "#FF8A65"])
    fig.update_xaxes(gridcolor="#22304A", zerolinecolor="#22304A")
    fig.update_yaxes(gridcolor="#22304A", zerolinecolor="#22304A")
    return fig
