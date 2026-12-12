# side_challenges/style.py — visual layer for the Intel Cycle Desk
"""A Cold War case file: manila paper, typewriter text, rubber stamps, index cards, red string.

Fits the SpyHack 2026 theme "a blast from the past" and looks nothing like a default dashboard.
"""
from __future__ import annotations

import html

import streamlit as st

RED, INK, OLIVE, OCHRE, MUTED = "#A4161A", "#1D3557", "#5B6B2F", "#C68B17", "#6B6156"
# names kept for app code that colours by meaning
AMBER, CYAN, GREEN = OCHRE, INK, OLIVE

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Special+Elite&family=Courier+Prime:wght@400;700&display=swap');
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(circle at 20% 10%, rgba(255,255,255,.35), transparent 40%),
    radial-gradient(circle at 80% 90%, rgba(120,90,40,.12), transparent 45%),
    repeating-linear-gradient(0deg, rgba(90,70,30,.035) 0 1px, transparent 1px 3px),
    #EDE3CC;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.4rem; max-width: 1250px; }
[data-testid="stSidebar"] { background: repeating-linear-gradient(90deg, #2B2A26 0 6px, #2E2D29 6px 12px); }
.cls-strip { position: fixed; top: 0; left: 0; right: 0; z-index: 999990; text-align: center;
  font: 700 12px/22px 'Courier Prime', monospace; letter-spacing: .35em; color: #EDE3CC; background: #A4161A; }
.cover { position: relative; background: #E2D3AE; border: 1px solid #B9A57A; padding: 26px 30px 22px;
  margin: 18px 0 22px; box-shadow: 6px 6px 0 rgba(60,45,20,.18); }
.cover::before { content: ''; position: absolute; top: -18px; left: 28px; width: 190px; height: 18px;
  background: #E2D3AE; border: 1px solid #B9A57A; border-bottom: none; border-radius: 6px 6px 0 0; }
.cover .tab { position: absolute; top: -15px; left: 40px; font: 700 11px 'Courier Prime', monospace;
  letter-spacing: .2em; color: #6B6156; }
.cover .file { font: 700 12px 'Courier Prime', monospace; letter-spacing: .25em; color: #6B6156; }
.cover h1 { font-family: 'Special Elite', monospace; font-size: 3rem; margin: 6px 0 2px; color: #221C14; letter-spacing: .04em; }
.cover .sub { font-size: 15px; color: #3B3428; max-width: 720px; }
.cover .redact { background: #221C14; color: #221C14; padding: 0 4px; border-radius: 1px; cursor: help; transition: all .25s; }
.cover .redact:hover { background: transparent; color: #A4161A; }
.cover .note { font-family: 'Caveat', cursive; font-size: 24px; color: #1D3557; transform: rotate(-2deg);
  margin-top: 10px; }
.stamp { display: inline-block; font: 700 18px 'Special Elite', monospace; letter-spacing: .12em; color: var(--c);
  border: 3px double var(--c); padding: 4px 12px; transform: rotate(var(--r, -6deg)); opacity: .85;
  mix-blend-mode: multiply; background: rgba(255,255,255,.08); }
.cover .stamps { position: absolute; right: 26px; top: 22px; display: flex; flex-direction: column; gap: 14px; align-items: flex-end; }
.routing { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0; margin: 0 0 22px;
  border: 1px solid #B9A57A; background: #F3ECDA; }
.routing .cell { padding: 10px 12px; border-right: 1px dashed #B9A57A; position: relative; }
.routing .cell:last-child { border-right: none; background: #F6E7C6; }
.routing .n { font: 700 10px 'Courier Prime', monospace; color: #A4161A; letter-spacing: .2em; }
.routing .t { font-family: 'Special Elite', monospace; font-size: 16px; color: #221C14; }
.routing .v { font-family: 'Caveat', cursive; font-size: 21px; color: #1D3557; line-height: 1.05; margin-top: 2px; }
.routing .tick { position: absolute; right: 8px; top: 6px; font-family: 'Caveat', cursive; font-size: 22px; color: #A4161A; }
.cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin-bottom: 18px; }
.card { background: #FBF7EC; border: 1px solid #CDBB90; padding: 10px 14px 12px; position: relative;
  background-image: repeating-linear-gradient(180deg, transparent 0 25px, rgba(29,53,87,.18) 25px 26px);
  box-shadow: 3px 4px 0 rgba(60,45,20,.15); transform: rotate(var(--r)); }
.card::before { content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--c); }
.card .pin { position: absolute; top: -7px; left: 50%; width: 12px; height: 12px; border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, #E5534B, #7A0F12); box-shadow: 1px 2px 2px rgba(0,0,0,.35); }
.card .l { font: 700 11px 'Courier Prime', monospace; letter-spacing: .15em; color: #6B6156; text-transform: uppercase; }
.card .v { font-family: 'Special Elite', monospace; font-size: 30px; color: #221C14; line-height: 1.25; }
.card .s { font-family: 'Caveat', cursive; font-size: 21px; color: var(--c); line-height: 1; }
.memo { background: #FBF7EC; border: 1px solid #CDBB90; border-left: 6px solid #A4161A; padding: 14px 18px;
  margin-bottom: 10px; font-size: 16px; box-shadow: 3px 3px 0 rgba(60,45,20,.12); }
.memo .tag { font: 700 12px 'Courier Prime', monospace; color: #FBF7EC; background: #A4161A; padding: 2px 8px;
  margin-right: 10px; letter-spacing: .2em; }
.memo b { color: #A4161A; }
.evidence { position: relative; background: #FBF7EC; border: 1px solid #CDBB90; padding: 18px 22px 16px 22px;
  box-shadow: 5px 5px 0 rgba(60,45,20,.15); }
.evidence .l { font: 700 11px 'Courier Prime', monospace; letter-spacing: .3em; color: var(--c); }
.evidence .v { font-family: 'Special Elite', monospace; font-size: 46px; color: #221C14; line-height: 1.1; }
.evidence .d { margin-top: 6px; font-size: 15px; }
.evidence .stamp { position: absolute; right: 26px; top: 22px; font-size: 22px; }
.verdict { display: flex; align-items: center; gap: 26px; background: #FBF7EC; border: 1px solid #CDBB90;
  padding: 18px 22px; box-shadow: 4px 4px 0 rgba(60,45,20,.12); margin-bottom: 10px; }
.verdict .stamp { font-size: 30px; padding: 6px 16px; }
.verdict .why { font-size: 15px; }
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 2px solid #B9A57A; }
.stTabs [data-baseweb="tab"] { background: #D9C79C; border: 1px solid #B9A57A; border-bottom: none;
  border-radius: 8px 8px 0 0; padding: 6px 14px; font-family: 'Courier Prime', monospace; font-weight: 700; }
.stTabs [aria-selected="true"] { background: #F3ECDA; transform: translateY(2px); }
.stTabs [data-baseweb="tab-highlight"] { background: transparent; }
h1, h2, h3, h4 { color: #221C14; }
h2::after, h3::after { content: ''; display: block; width: 70px; height: 3px; background: #A4161A; margin-top: 4px; }
.slim { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #221C14;
  padding: 10px 0 6px; margin: 8px 0 16px; }
.slim .file { font: 700 12px 'Courier Prime', monospace; letter-spacing: .2em; color: #6B6156; }
.slim .title { font-family: 'Special Elite', monospace; font-size: 22px; color: #221C14; }
.chapter { margin: 26px 0 16px; padding: 18px 0 12px; border-top: 3px double #221C14; border-bottom: 1px solid #B9A57A; }
.chapter .num { font: 700 13px 'Courier Prime', monospace; letter-spacing: .45em; color: #A4161A; }
.chapter .ttl { font-family: 'Special Elite', monospace; font-size: 2.6rem; color: #221C14; line-height: 1.1; }
.chapter .meta { margin-top: 6px; font-size: 15px; color: #3B3428; }
.chapter .stage { font: 700 11px 'Courier Prime', monospace; letter-spacing: .15em; text-transform: uppercase;
  color: #FBF7EC; background: #1D3557; padding: 2px 8px; margin-right: 8px; }
[data-testid="stSidebar"] [role="radiogroup"] label { background: #E2D3AE; color: #221C14 !important; margin: 0 0 6px 0;
  padding: 6px 10px; border-left: 6px solid #B9A57A; width: 100%; font-family: 'Courier Prime', monospace; font-weight: 700; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #F3ECDA; border-left-color: #A4161A;
  transform: translateX(8px); }
[data-testid="stSidebar"] [role="radiogroup"] label p { color: #221C14 !important; }
[data-testid="stSidebar"] [role="radiogroup"] { width: 100%; }
[data-testid="stSidebar"] [role="radiogroup"] label { box-sizing: border-box; width: 100% !important; }
[data-testid="stSidebar"] [role="radiogroup"] > div { width: 100%; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none !important; }
@media (max-width: 900px) { .routing { grid-template-columns: repeat(3, 1fr); } .cards { grid-template-columns: repeat(2, 1fr); }
  .cover .stamps { position: static; margin-top: 10px; align-items: flex-start; } }
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="cls-strip">EXERCISE · UNCLASSIFIED · SYNTHETIC DATA</div>', unsafe_allow_html=True)


def slim_header():
    st.markdown('<div class="slim"><span class="file">FILE No. TC/2026/1212 · OPERATION GANTRY</span>'
                '<span class="title">INTEL CYCLE DESK</span></div>', unsafe_allow_html=True)


def chapter(num: str, title: str, stage: str, lede: str):
    st.markdown(f'<div class="chapter"><div class="num">CHAPTER {html.escape(num)}</div>'
                f'<div class="ttl">{html.escape(title)}</div>'
                f'<div class="meta"><span class="stage">{html.escape(stage)}</span> {html.escape(lede)}</div></div>',
                unsafe_allow_html=True)


def stamp(text: str, colour: str = RED, rot: str = "-6deg") -> str:
    return f'<span class="stamp" style="--c:{colour};--r:{rot}">{html.escape(text)}</span>'


def hero(ai_label: str):
    st.markdown(f"""
<div class="cover">
  <div class="tab">CASE FILE</div>
  <div class="file">FILE No. TC/2026/1212 · TEAM CHAOS · SPYHACK 2026</div>
  <h1>INTEL CYCLE DESK</h1>
  <div class="sub">Operation GANTRY. Raw reporting in, a decision-ready assessment out, and every rumour checked
  on the way. Source identities: <span class="redact" title="hover to declassify">all synthetic, nobody real</span>.</div>
  <div class="note">→ one desk, two challenges: Intelligence Evolved + No Time to Lie</div>
  <div class="stamps">{stamp("EXERCISE", RED, "-8deg")}{stamp(ai_label, INK, "4deg")}</div>
</div>""", unsafe_allow_html=True)


def ribbon(stages: list[tuple[str, str]]):
    cells = []
    for i, (title, value) in enumerate(stages, 1):
        cells.append(f'<div class="cell"><span class="tick">✓</span><div class="n">STAGE {i}</div>'
                     f'<div class="t">{html.escape(title)}</div><div class="v">{html.escape(value)}</div></div>')
    st.markdown(f'<div class="routing">{"".join(cells)}</div>', unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str, str]]):
    """items: (label, value, handwritten note, colour) shown as pinned index cards."""
    rots = ["-1.2deg", "0.8deg", "-0.6deg", "1.1deg"]
    cells = "".join(f'<div class="card" style="--c:{c};--r:{rots[i % 4]}"><span class="pin"></span>'
                    f'<div class="l">{html.escape(l)}</div><div class="v">{html.escape(v)}</div>'
                    f'<div class="s">{html.escape(s)}</div></div>'
                    for i, (l, v, s, c) in enumerate(items))
    st.markdown(f'<div class="cards">{cells}</div>', unsafe_allow_html=True)


def note(text_html: str):
    st.markdown(f'<div class="memo">{text_html}</div>', unsafe_allow_html=True)


def bluf(text_html: str):
    st.markdown(f'<div class="memo"><span class="tag">BLUF</span>{text_html}</div>', unsafe_allow_html=True)


def bigcard(label: str, value: str, detail_html: str, colour: str):
    word = {RED: "FRAGILE", OCHRE: "CAUTION", OLIVE: "ROBUST"}.get(colour, "ASSESSED")
    st.markdown(f'<div class="evidence" style="--c:{colour}">{stamp(word, colour, "-7deg")}'
                f'<div class="l">{html.escape(label)}</div><div class="v">{html.escape(value)}</div>'
                f'<div class="d">{detail_html}</div></div>', unsafe_allow_html=True)


def verdict(word: str, colour: str, why_html: str):
    st.markdown(f'<div class="verdict">{stamp(word, colour, "-9deg")}<div class="why">{why_html}</div></div>',
                unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(template="simple_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(251,247,236,.7)",
                      font=dict(family="Courier Prime, monospace", color="#221C14"),
                      colorway=[RED, INK, OLIVE, OCHRE, "#6B4E9B", MUTED])
    fig.update_xaxes(gridcolor="#D9C79C", linecolor="#B9A57A")
    fig.update_yaxes(gridcolor="#D9C79C", linecolor="#B9A57A")
    return fig
