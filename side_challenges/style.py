# side_challenges/style.py — visual layer for the Intel Cycle Desk
"""Liquid-glass intelligence console.

Frosted glass panels floating over a slow-moving "ops room" backdrop (aurora light, map grid,
radar sweep). Headlines decrypt letter by letter; numbers count up. CSS only, no JavaScript,
so it works offline and inside Codespaces.
"""
from __future__ import annotations

import html
import re

import streamlit as st

CYAN, GREEN, AMBER, RED, VIOLET, MUTED = "#5AC8FA", "#3DDC97", "#FFB547", "#FF5A6E", "#A78BFA", "#8A94A6"
# names kept for app code that colours by meaning
INK, OLIVE, OCHRE = CYAN, GREEN, AMBER

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700;800&family=IBM+Plex+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;600;700&display=swap');
:root { --glass: linear-gradient(135deg, rgba(255,255,255,.13), rgba(255,255,255,.04));
  --edge: rgba(255,255,255,.16); --hi: rgba(255,255,255,.38); --txt: #E6EDF7; --dim: #93A1B8; }

/* ---------- backdrop: aurora, grid, scan line ---------- */
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1100px 620px at 8% -12%, rgba(30,90,160,.55), transparent 60%),
    radial-gradient(900px 600px at 105% 15%, rgba(110,60,190,.40), transparent 58%),
    radial-gradient(900px 520px at 45% 115%, rgba(10,120,130,.40), transparent 60%),
    #050A16;
}
[data-testid="stAppViewContainer"]::before { content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image: linear-gradient(rgba(90,200,250,.06) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(90,200,250,.06) 1px, transparent 1px);
  background-size: 48px 48px; mask-image: radial-gradient(ellipse at 50% 30%, #000 30%, transparent 80%); }
[data-testid="stAppViewContainer"]::after { content: ''; position: fixed; left: 0; right: 0; height: 160px; top: -160px;
  pointer-events: none; z-index: 0; background: linear-gradient(180deg, transparent, rgba(90,200,250,.07), transparent);
  animation: scan 9s linear infinite; }
@keyframes scan { to { transform: translateY(calc(100vh + 160px)); } }
.orbs { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
.orbs i { position: absolute; border-radius: 50%; filter: blur(60px); opacity: .55; animation: drift 26s ease-in-out infinite alternate; }
.orbs i:nth-child(1) { width: 420px; height: 420px; left: 6%; top: 18%; background: #1E6FD9; }
.orbs i:nth-child(2) { width: 360px; height: 360px; right: 8%; top: 8%; background: #7C3AED; animation-duration: 32s; }
.orbs i:nth-child(3) { width: 380px; height: 380px; left: 42%; bottom: -8%; background: #0EA5A4; animation-duration: 38s; }
@keyframes drift { 0% { transform: translate(0,0) scale(1); } 50% { transform: translate(80px,-60px) scale(1.15); }
  100% { transform: translate(-60px,50px) scale(.9); } }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.6rem; max-width: 1280px; position: relative; z-index: 1; }
html, body, [data-testid="stAppViewContainer"] { color: var(--txt); font-family: 'IBM Plex Sans', sans-serif; }
h1, h2, h3, h4 { font-family: 'Sora', sans-serif !important; color: #F4F8FF !important; letter-spacing: -.01em; }
h4 { margin-top: 1.2rem !important; }

/* ---------- the glass ---------- */
.glass, [data-testid="stExpander"] details, [data-testid="stForm"], [data-testid="stDataFrame"],
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  background: var(--glass) !important; backdrop-filter: blur(22px) saturate(170%); -webkit-backdrop-filter: blur(22px) saturate(170%);
  border: 1px solid var(--edge) !important; border-radius: 20px !important;
  box-shadow: inset 0 1px 0 var(--hi), inset 0 -1px 0 rgba(255,255,255,.04), 0 18px 50px rgba(0,0,0,.38); }
.glass { position: relative; overflow: hidden; }
.glass::before { content: ''; position: absolute; inset: 0; pointer-events: none; border-radius: inherit;
  background: radial-gradient(120% 70% at 0% 0%, rgba(255,255,255,.22), transparent 45%); }
.glass::after { content: ''; position: absolute; top: 0; bottom: 0; width: 40%; left: -60%; pointer-events: none;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.10), transparent); transform: skewX(-18deg);
  animation: shine 7s ease-in-out infinite; }
@keyframes shine { 0%, 70% { left: -60%; } 100% { left: 130%; } }
.rise { animation: rise .7s cubic-bezier(.2,.8,.2,1) both; animation-delay: calc(var(--d, 0) * 90ms); }
@keyframes rise { from { opacity: 0; transform: translateY(14px) scale(.98); filter: blur(6px); } to { opacity: 1; transform: none; filter: none; } }

/* ---------- animated text & numbers ---------- */
.dc { display: inline-block; white-space: pre; animation: dc .55s cubic-bezier(.2,.8,.2,1) both;
  animation-delay: calc(var(--i) * 28ms); }
@keyframes dc { 0% { opacity: 0; filter: blur(8px); transform: translateY(.35em); color: #5AC8FA; text-shadow: 0 0 12px #5AC8FA; }
  60% { opacity: 1; color: #9BE3FF; } 100% { opacity: 1; filter: none; transform: none; } }
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }
.count { --n: var(--to); animation: countup 1.6s cubic-bezier(.16,.84,.3,1) both; counter-reset: n var(--n);
  font-variant-numeric: tabular-nums; }
.count::before { content: counter(n); }
@keyframes countup { from { --n: 0; } to { --n: var(--to); } }

/* ---------- classification strip ---------- */
.cls-strip { position: fixed; top: 0; left: 0; right: 0; z-index: 999990; height: 24px; display: flex; align-items: center;
  justify-content: center; gap: 14px; font: 600 11px/24px 'JetBrains Mono', monospace; letter-spacing: .32em; color: #CFF3E1;
  background: rgba(16,60,44,.55); backdrop-filter: blur(14px); border-bottom: 1px solid rgba(61,220,151,.35); }
.live { width: 7px; height: 7px; border-radius: 50%; background: #FF5A6E; box-shadow: 0 0 0 0 rgba(255,90,110,.7); animation: ping 1.8s infinite; }
@keyframes ping { 70% { box-shadow: 0 0 0 8px rgba(255,90,110,0); } 100% { box-shadow: 0 0 0 0 rgba(255,90,110,0); } }

/* ---------- hero ---------- */
.hero { display: grid; grid-template-columns: 1fr 230px; gap: 26px; padding: 28px 32px; margin: 14px 0 22px; }
.eyebrow { font: 600 11px 'JetBrains Mono', monospace; letter-spacing: .3em; color: var(--dim); text-transform: uppercase; }
.hero .htitle { font: 800 3.4rem/1.05 'Sora', sans-serif; margin: 8px 0 6px; letter-spacing: -.02em;
  color: #FFFFFF; text-shadow: 0 0 28px rgba(90,200,250,.45); }
.hero .code { font: 700 15px 'JetBrains Mono', monospace; color: #5AC8FA; letter-spacing: .25em; }
.hero .sub { color: #C9D4E5; font-size: 15.5px; max-width: 760px; margin-top: 10px; line-height: 1.55; }
.chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; }
.chip { font: 600 11px 'JetBrains Mono', monospace; letter-spacing: .14em; padding: 5px 11px; border-radius: 999px;
  color: var(--c); border: 1px solid color-mix(in srgb, var(--c) 55%, transparent);
  background: color-mix(in srgb, var(--c) 14%, transparent); }
.radar { position: relative; width: 210px; height: 210px; border-radius: 50%; align-self: center; justify-self: center;
  background: radial-gradient(circle, transparent 0 32%, rgba(90,200,250,.18) 32.5% 33%, transparent 33.5% 65%,
              rgba(90,200,250,.18) 65.5% 66%, transparent 66.5%), rgba(6,20,40,.55);
  border: 1px solid rgba(90,200,250,.35); box-shadow: inset 0 0 40px rgba(90,200,250,.15), 0 0 40px rgba(90,200,250,.12); overflow: hidden; }
.radar::before { content: ''; position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(from 0deg, rgba(90,200,250,.55), rgba(90,200,250,0) 70deg); animation: sweep 4s linear infinite; }
.radar::after { content: ''; position: absolute; left: 50%; top: 0; bottom: 0; width: 1px; background: rgba(90,200,250,.2);
  box-shadow: 0 0 0 0 transparent; }
@keyframes sweep { to { transform: rotate(360deg); } }
.blip { position: absolute; width: 8px; height: 8px; border-radius: 50%; background: var(--c); box-shadow: 0 0 12px var(--c);
  animation: blip 4s ease-out infinite; animation-delay: var(--t); }
@keyframes blip { 0%, 100% { opacity: .15; transform: scale(.8); } 8% { opacity: 1; transform: scale(1.4); } }

/* ---------- slim header ---------- */
.slim { display: flex; justify-content: space-between; align-items: center; padding: 12px 20px; margin: 10px 0 16px; border-radius: 16px; }
.slim .file { font: 600 11px 'JetBrains Mono', monospace; letter-spacing: .25em; color: var(--dim); }
.slim .title { font: 800 18px 'Sora', sans-serif; letter-spacing: .12em; color: #fff; }

/* ---------- stage ribbon ---------- */
.routing { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin: 0 0 18px; }
.routing .cell { padding: 12px 14px; border-radius: 16px; }
.routing .n { font: 600 10px 'JetBrains Mono', monospace; color: #5AC8FA; letter-spacing: .24em; }
.routing .t { font: 700 15px 'Sora', sans-serif; color: #fff; margin-top: 2px; }
.routing .v { font: 500 12.5px 'JetBrains Mono', monospace; color: var(--dim); margin-top: 4px; }
.routing .dot { position: absolute; right: 12px; top: 12px; width: 8px; height: 8px; border-radius: 50%; background: #3DDC97;
  box-shadow: 0 0 10px #3DDC97; }
.routing .bar { position: absolute; left: 0; bottom: 0; height: 2px; width: 100%;
  background: linear-gradient(90deg, transparent, #5AC8FA, transparent); animation: load 1.4s ease-out both; animation-delay: calc(var(--d) * 120ms); }
@keyframes load { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* ---------- KPI tiles ---------- */
.cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 16px; }
.card { padding: 16px 18px 14px; }
.card .l { font: 600 10.5px 'JetBrains Mono', monospace; letter-spacing: .2em; color: var(--dim); text-transform: uppercase; }
.card .v { font: 800 36px 'Sora', sans-serif; color: #fff; line-height: 1.15; margin-top: 6px; }
.card .v small { font-size: 16px; font-weight: 600; color: var(--dim); margin-left: 6px; }
.card .s { font: 600 12px 'JetBrains Mono', monospace; color: var(--c); letter-spacing: .08em; margin-top: 2px; }
.card .glow { position: absolute; right: -30px; top: -30px; width: 110px; height: 110px; border-radius: 50%;
  background: var(--c); opacity: .22; filter: blur(30px); }

/* ---------- memo / BLUF ---------- */
.memo { padding: 15px 20px; margin-bottom: 12px; font-size: 16px; line-height: 1.55; border-left: 3px solid var(--c, #5AC8FA) !important; }
.memo .tag { font: 700 11px 'JetBrains Mono', monospace; color: #04111F; background: #5AC8FA; padding: 3px 9px;
  margin-right: 12px; letter-spacing: .2em; border-radius: 6px; }
.memo b { color: #9BE3FF; }

/* ---------- big evidence card / verdict ---------- */
.evidence { padding: 22px 26px 20px; }
.evidence .l { font: 600 11px 'JetBrains Mono', monospace; letter-spacing: .3em; color: var(--c); }
.evidence .v { font: 800 54px 'Sora', sans-serif; color: #fff; line-height: 1.08; }
.evidence .v small { font-size: 22px; color: var(--dim); margin-left: 8px; }
.evidence .d { margin-top: 8px; font-size: 15px; color: #C9D4E5; max-width: 900px; }
.evidence .badge, .verdict .badge { position: absolute; right: 24px; top: 22px; }
.badge { font: 800 15px 'JetBrains Mono', monospace; letter-spacing: .22em; color: var(--c); padding: 8px 16px; border-radius: 12px;
  border: 1px solid color-mix(in srgb, var(--c) 60%, transparent); background: color-mix(in srgb, var(--c) 16%, transparent);
  box-shadow: 0 0 28px color-mix(in srgb, var(--c) 35%, transparent), inset 0 1px 0 rgba(255,255,255,.25);
  animation: pulse 2.6s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 0 44px color-mix(in srgb, var(--c) 55%, transparent), inset 0 1px 0 rgba(255,255,255,.25); } }
.verdict { display: flex; align-items: center; gap: 24px; padding: 20px 24px; margin-bottom: 12px; }
.verdict .badge { position: static; font-size: 22px; padding: 12px 20px; }
.verdict .why { font-size: 15.5px; color: #DCE5F2; }
.verdict .why b { color: #fff; }

/* ---------- chapter header ---------- */
.chapter { margin: 24px 0 14px; padding: 4px 0 10px; }
.chapter .num { font: 600 12px 'JetBrains Mono', monospace; letter-spacing: .4em; color: #5AC8FA; }
.chapter .ttl { font: 800 2.5rem 'Sora', sans-serif; color: #fff; line-height: 1.12; letter-spacing: -.02em; }
.chapter .meta { margin-top: 8px; font-size: 15px; color: #C9D4E5; display: flex; gap: 10px; align-items: center; }
.chapter .line { height: 1px; margin-top: 14px; background: linear-gradient(90deg, #5AC8FA, rgba(167,139,250,.6), transparent);
  animation: load 1s ease-out both; transform-origin: left; }
.pager { text-align: center; font: 600 13px 'JetBrains Mono', monospace; letter-spacing: .3em; color: var(--dim); padding-top: 8px; }

/* ---------- native widgets ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  background: linear-gradient(135deg, rgba(255,255,255,.14), rgba(255,255,255,.05)) !important; color: #EAF6FF !important;
  border: 1px solid rgba(255,255,255,.22) !important; border-radius: 14px !important; backdrop-filter: blur(16px);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.35), 0 8px 24px rgba(0,0,0,.3); transition: all .25s; font-weight: 600; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: #5AC8FA !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.35), 0 0 24px rgba(90,200,250,.35); transform: translateY(-1px); }
.stButton > button[kind="primary"] { background: linear-gradient(135deg, rgba(90,200,250,.55), rgba(124,58,237,.45)) !important;
  border-color: rgba(155,227,255,.6) !important; }
[data-testid="stExpander"] summary { font-family: 'Sora', sans-serif; }
[data-testid="stCode"] pre, .stCode pre { background: rgba(4,12,26,.65) !important; border: 1px solid rgba(90,200,250,.18);
  border-radius: 14px !important; }
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="textarea"] { background: rgba(255,255,255,.06) !important;
  border-radius: 12px !important; border-color: rgba(255,255,255,.18) !important; }
[data-testid="stAlert"] { background: rgba(61,220,151,.10) !important; border: 1px solid rgba(61,220,151,.35); border-radius: 16px; backdrop-filter: blur(16px); }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: rgba(8,14,30,.55) !important; backdrop-filter: blur(26px) saturate(160%);
  border-right: 1px solid rgba(255,255,255,.10); }
[data-testid="stSidebar"] h3 { font: 600 11px 'JetBrains Mono', monospace !important; letter-spacing: .28em; color: #93A1B8 !important;
  text-transform: uppercase; }
[data-testid="stSidebar"] [role="radiogroup"], [data-testid="stSidebar"] [data-testid="stRadio"],
[data-testid="stSidebar"] [data-testid="stRadio"] > div { width: 100% !important; gap: 6px; }
[data-testid="stSidebar"] [data-testid="stRadioOption"], [data-testid="stSidebar"] [data-testid="stRadioOption"] > div { width: 100% !important; }
[data-testid="stSidebar"] [role="radiogroup"] > div { width: 100%; }
[data-testid="stSidebar"] [role="radiogroup"] label { box-sizing: border-box; width: 100% !important; margin: 0;
  padding: 9px 12px; border-radius: 12px; border: 1px solid rgba(255,255,255,.08); background: rgba(255,255,255,.04);
  transition: all .25s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.09); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: linear-gradient(135deg, rgba(90,200,250,.28), rgba(124,58,237,.22)); border-color: rgba(155,227,255,.55);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.3), 0 0 22px rgba(90,200,250,.25); }
[data-testid="stSidebar"] [role="radiogroup"] label p { color: #E6EDF7 !important; font: 500 14px 'IBM Plex Sans', sans-serif; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none !important; }
@media (max-width: 900px) { .routing { grid-template-columns: repeat(3, 1fr); } .cards { grid-template-columns: repeat(2, 1fr); }
  .hero { grid-template-columns: 1fr; } .radar { display: none; } }
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="orbs"><i></i><i></i><i></i></div>'
                '<div class="cls-strip"><span class="live"></span>EXERCISE · OFFICIAL-SENSITIVE (SIMULATED) · '
                'SYNTHETIC DATA</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- animation helpers
def decrypt(text: str) -> str:
    """Letters resolve one by one, like a message being decrypted."""
    return "".join(f'<span class="dc" style="--i:{i}">{html.escape(ch)}</span>' for i, ch in enumerate(text))


def count(n: int, suffix: str = "") -> str:
    """A number that counts up from zero."""
    return f'<span class="count" style="--to:{int(n)}"></span>{html.escape(suffix)}'


def animate_value(value: str) -> str:
    """'63%' or '4 sources' counts up; anything else (e.g. 'H1') decrypts."""
    m = re.fullmatch(r"(\d+)(%?)(?:\s+(.*))?", value.strip())
    if m:
        tail = f"<small>{html.escape(m.group(3))}</small>" if m.group(3) else ""
        return count(int(m.group(1)), m.group(2)) + tail
    return decrypt(value)


def _chip(text: str, colour: str) -> str:
    return f'<span class="chip" style="--c:{colour}">{html.escape(text)}</span>'


# ---------------------------------------------------------------- layout pieces
def slim_header(sc: dict):
    st.markdown(f'<div class="slim glass"><span class="file">FILE {html.escape(sc.get("file_no", ""))} · OPERATION '
                f'{html.escape(sc.get("codename", ""))}</span><span class="title">INTEL CYCLE DESK</span></div>',
                unsafe_allow_html=True)


def chapter(num: str, title: str, stage: str, lede: str):
    st.markdown(f'<div class="chapter"><div class="num">CHAPTER {html.escape(num)}</div>'
                f'<div class="ttl">{decrypt(title)}</div>'
                f'<div class="meta">{_chip(stage.upper(), CYAN)} {html.escape(lede)}</div><div class="line"></div></div>',
                unsafe_allow_html=True)


def hero(ai_label: str, sc: dict):
    blips = "".join(f'<span class="blip" style="left:{x}%;top:{y}%;--c:{c};--t:{t}s"></span>'
                    for x, y, c, t in [(68, 30, RED, 0.6), (30, 62, AMBER, 2.1), (58, 72, GREEN, 3.0), (40, 24, CYAN, 1.2)])
    st.markdown(f"""
<div class="hero glass rise">
  <div>
    <div class="eyebrow">Team Chaos · SpyHack 2026 · File {html.escape(sc.get("file_no", ""))}</div>
    <div class="htitle">{decrypt("INTEL CYCLE DESK")}</div>
    <div class="code">OPERATION {decrypt(sc.get("codename", ""))}</div>
    <div class="sub">{html.escape(sc.get("summary", ""))}</div>
    <div class="chips">{_chip("INTELLIGENCE EVOLVED", CYAN)}{_chip("NO TIME TO LIE", VIOLET)}{_chip(ai_label, GREEN)}{_chip("SYNTHETIC · NOBODY REAL", AMBER)}</div>
  </div>
  <div class="radar">{blips}</div>
</div>""", unsafe_allow_html=True)


def ribbon(stages: list[tuple[str, str]]):
    cells = []
    for i, (title, value) in enumerate(stages, 1):
        cells.append(f'<div class="cell glass rise" style="--d:{i}"><span class="dot"></span><div class="n">STAGE {i:02d}</div>'
                     f'<div class="t">{html.escape(title)}</div><div class="v">{html.escape(value)}</div>'
                     f'<span class="bar" style="--d:{i}"></span></div>')
    st.markdown(f'<div class="routing">{"".join(cells)}</div>', unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str, str]]):
    """items: (label, value, note, colour) shown as glass tiles; numbers count up, codes decrypt."""
    cells = "".join(f'<div class="card glass rise" style="--c:{c};--d:{i}"><span class="glow"></span>'
                    f'<div class="l">{html.escape(l)}</div><div class="v">{animate_value(v)}</div>'
                    f'<div class="s">{html.escape(s)}</div></div>'
                    for i, (l, v, s, c) in enumerate(items))
    st.markdown(f'<div class="cards">{cells}</div>', unsafe_allow_html=True)


def note(text_html: str):
    st.markdown(f'<div class="memo glass rise">{text_html}</div>', unsafe_allow_html=True)


def bluf(text_html: str):
    st.markdown(f'<div class="memo glass rise"><span class="tag">BLUF</span>{text_html}</div>', unsafe_allow_html=True)


def bigcard(label: str, value: str, detail_html: str, colour: str):
    word = {RED: "FRAGILE", AMBER: "CAUTION", GREEN: "ROBUST"}.get(colour, "ASSESSED")
    st.markdown(f'<div class="evidence glass rise" style="--c:{colour}"><span class="badge" style="--c:{colour}">{word}</span>'
                f'<div class="l">{html.escape(label)}</div><div class="v">{animate_value(value)}</div>'
                f'<div class="d">{detail_html}</div></div>', unsafe_allow_html=True)


def verdict(word: str, colour: str, why_html: str):
    st.markdown(f'<div class="verdict glass rise" style="--c:{colour}"><span class="badge" style="--c:{colour}">'
                f'{decrypt(word)}</span><div class="why">{why_html}</div></div>', unsafe_allow_html=True)


def stamp(text: str, colour: str = RED, rot: str = "0deg") -> str:   # kept for compatibility
    return f'<span class="badge" style="--c:{colour}">{html.escape(text)}</span>'


def style_fig(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,.03)",
                      font=dict(family="IBM Plex Sans, sans-serif", color="#C9D4E5"),
                      colorway=[CYAN, VIOLET, GREEN, AMBER, RED, MUTED],
                      hoverlabel=dict(bgcolor="rgba(10,20,40,.9)", font_family="JetBrains Mono"))
    fig.update_xaxes(gridcolor="rgba(255,255,255,.07)", linecolor="rgba(255,255,255,.15)", zerolinecolor="rgba(255,255,255,.15)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.07)", linecolor="rgba(255,255,255,.15)", zerolinecolor="rgba(255,255,255,.15)")
    return fig
