# side_challenges/app.py — run with:  python -m streamlit run side_challenges/app.py
"""Side challenge "Intelligence Evolved": a tool that aids every stage of the intelligence cycle.

Direction -> Collection -> Processing -> Analysis -> Dissemination -> Feedback, on one
synthetic scenario. The assessment re-runs live when new evidence arrives.
"""
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import networkx as nx  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from src.spyhack import llm  # noqa: E402
from src.spyhack.tools import intel_cycle as ic  # noqa: E402
import style as ui  # noqa: E402

st.set_page_config(page_title="Team Chaos · Intel Cycle Desk", page_icon="🛰️", layout="wide")
ui.inject()

CASES = ic.list_scenarios()
CASE_NAMES = list(CASES)
if st.session_state.get("case") not in CASES:
    st.session_state.case = CASE_NAMES[0]
SC = ic.load_scenario(CASES[st.session_state.case])
HYP = SC["hypotheses"]


# ---------------------------------------------------------------- state
def reset():
    st.session_state.sources = [dict(s) for s in SC["sources"]]
    st.session_state.overrides = {}
    st.session_state.pirs = SC["cached_direction"]["pirs"]
    st.session_state.pir_mode = "cached"
    st.session_state.history = []
    st.session_state.changelog = []
    st.session_state.audit = [f"{_now()} Scenario loaded: {len(SC['sources'])} sources."]
    st.session_state.polished = None
    st.session_state.ach_reasons = {}


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def log(msg: str):
    st.session_state.audit.append(f"{_now()} {msg}")


if "sources" not in st.session_state or st.session_state.get("loaded_case") != st.session_state.case:
    reset()
    st.session_state.loaded_case = st.session_state.case
    st.session_state.pop("verify_pick", None)

S = st.session_state
grades, processed, A, flags, pirs = ic.run_all(SC, S.sources, S.overrides, S.pirs)
if not S.history:
    S.history.append({"step": "Start", **A.probabilities})


def add_source(src: dict, label: str):
    before = A
    S.sources.append(src)
    g2, _, a2, _, _ = ic.run_all(SC, S.sources, S.overrides, S.pirs)
    changes = ic.diff_assessments(before, a2, HYP)
    S.history.append({"step": label, **a2.probabilities})
    S.changelog.append({"when": _now(), "what": f"{src['id']} added ({g2[src['id']].code}): {src['title']}",
                        "changes": changes or ["No material change"]})
    S.polished = None
    log(f"New source {src['id']} ingested; assessment re-run.")


def ingest_pasted(txt: str, note: str) -> str:
    """Analyse a pasted source with the AI (or offline rules) and add it to the case."""
    n = sum(s["id"].startswith("P") for s in S.sources) + 1
    new_id = f"P{n}"   # P = pasted; never clashes with scenario ids such as the late report S9
    out = llm.analyse_source(txt, note, HYP, SC["claim_keys"])
    if out:
        src = {"id": new_id, "title": out["title"], "origin": out["origin"], "origin_note": note,
               "collected": datetime.now().strftime("%Y-%m-%dT%H:%M"),
               "event_time": out["event_time"] or None, "event": out["event"], "text": txt,
               "entities": out["entities"], "claims": out["claims"], "ach": out["ach"],
               "llm_markers": out.get("manipulation_techniques", [])}
        S.ach_reasons[new_id] = out["ach_reasons"]
    else:
        src = {"id": new_id, "title": "Pasted source (offline: not analysed)", "origin": "unknown",
               "origin_note": note, "collected": datetime.now().strftime("%Y-%m-%dT%H:%M"),
               "event": "Pasted source", "text": txt, "claims": {}, "ach": {h: "N" for h in HYP}}
        st.warning("AI unavailable: added with rule-based checks only. Rate it in the ACH yourself.")
    add_source(src, f"+{new_id}")
    return new_id


# ---------------------------------------------------------------- chapters (the case file's sections)
CHAPTERS = [
    ("I", "The question", "Direction", "What does the decision-maker need to know?"),
    ("II", "The evidence", "Collection", "Every source graded before we trust it."),
    ("III", "Rumour check", "No Time to Lie", "Is this real? Verify a claim before anyone acts on it."),
    ("IV", "Decoding the file", "Processing", "Raw text turned into names, indicators, a timeline and links."),
    ("V", "Weighing it up", "Analysis", "Competing explanations tested against every piece of evidence."),
    ("VI", "Are we being played?", "Deception test", "How much deception would it take to change our mind?"),
    ("VII", "The report", "Dissemination", "A bottom-line-up-front assessment for the decision-maker."),
    ("VIII", "New intelligence", "Feedback", "New evidence arrives and the assessment evolves."),
]
LABELS = [f"{n} · {title}" for n, title, _, _ in CHAPTERS]
if "page_label" not in st.session_state:
    st.session_state.page_label = LABELS[0]


def goto(i: int):
    st.session_state.page_label = LABELS[max(0, min(len(LABELS) - 1, i))]


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🗂️ Active case")
    st.selectbox("Case", CASE_NAMES, key="case", label_visibility="collapsed",
                 help="Switch between synthetic case files. Switching resets the analysis.")
    st.caption(SC["summary"])
    st.markdown("### Chapters")
    st.radio("Chapter", LABELS, key="page_label", label_visibility="collapsed")
    PAGE = LABELS.index(st.session_state.page_label)
    st.divider()
    st.markdown("### Case controls")
    st.write("AI:", f"🟢 {llm.provider()} online" if llm.available() else "⚪ offline (cached results)")
    st.caption("Every AI output is checked by the analyst and every override is logged.")
    if st.button("Reset scenario"):
        reset()
        st.rerun()
    st.caption("SYNTHETIC scenario. All names, IPs and accounts are invented.")

# ---------------------------------------------------------------- header
if PAGE == 0:
    ui.hero(f"AI: {llm.provider()}".upper() if llm.available() else "OFFLINE", SC)
else:
    ui.slim_header(SC)
status_rows = ic.pir_status(pirs, S.sources)
gaps_open = sum(r["status"] != "Answered" for r in status_rows)
n_decoded = sum(len(p["decoded"]) for p in processed.values())
ST = ic.stress_test(HYP, S.sources, grades)
cost = ST["deception_cost"]
cost_txt = f"{cost['k']} source{'s' if cost['k'] > 1 else ''}" if cost else f">{ST['max_k']} sources"
ui.ribbon([
    ("Direction", f"{len(S.pirs)} PIRs · {gaps_open} gaps"),
    ("Collection", f"{len(S.sources)} sources · {len(flags)} flags"),
    ("Processing", f"{n_decoded} decoded · {len(ic.links(S.sources, processed))} pivots"),
    ("Analysis", f"{A.leading} · {A.probabilities[A.leading]:.0%}"),
    ("Dissemination", "BLUF ready"),
    ("Feedback", f"{len(S.changelog)} updates"),
])
lead_colour = {"almost certain": ui.OLIVE, "highly likely": ui.OLIVE, "likely": ui.OCHRE}.get(A.phia, ui.INK)
fakes = sum(ic.verify_source(s["id"], S.sources, grades)["verdict"].startswith("LIKELY FALSE") for s in S.sources)
ui.kpis([
    ("Leading hypothesis", A.leading, A.phia.upper(), lead_colour),
    ("Open intelligence gaps", str(gaps_open), "of " + str(len(S.pirs)) + " PIRs", ui.RED if gaps_open else ui.GREEN),
    ("Sources flagged false", str(fakes), f"of {len(S.sources)} checked", ui.RED if fakes else ui.GREEN),
    ("Deception cost", cost_txt, "to flip our call", ui.GREEN if not cost or cost["k"] >= 3 else ui.RED),
])
ui.bluf(f"It is <b>{A.phia}</b> ({ui.count(round(A.probabilities[A.leading] * 100), '%')}) that "
        f"{SC.get('bluf_lead', 'the incident was caused by')} <b>{HYP[A.leading]}</b>.")

num, title, stage, lede = CHAPTERS[PAGE]
ui.chapter(num, title, stage, lede)

# ---------------------------------------------------------------- 1 direction
if PAGE == 0:
    q = st.text_area("Intelligence requirement", SC["requirement"], height=80)
    col_a, col_b = st.columns([1, 3])
    if col_a.button("Break into PIRs", type="primary"):
        with st.spinner(f"Asking {llm.provider()}..."):
            out = llm.decompose_requirement(q, SC["claim_keys"])
        if out and out.get("pirs"):
            S.pirs, S.pir_mode = out["pirs"], llm.provider()
            log(f"PIRs generated by {llm.provider()} and accepted by analyst.")
        else:
            S.pirs, S.pir_mode = SC["cached_direction"]["pirs"], "cached"
            log("PIRs loaded from cached set (offline).")
        st.rerun()
    col_b.caption(f"PIR source: {S.pir_mode}. Each PIR is tied to the claims that would answer it, "
                  "so the tool can show which questions are still gaps.")
    status = {r["id"]: r for r in ic.pir_status(S.pirs, S.sources)}
    for p in S.pirs:
        r = status[p["id"]]
        icon = {"Answered": "🟢", "Partial": "🟡", "GAP": "🔴"}[r["status"]]
        with st.expander(f"{icon} {p['id']}: {p['question']} ({r['status']})"):
            st.write("**Indicators:**", "; ".join(p.get("indicators", [])))
            st.write("**Collect from:**", "; ".join(p.get("collection", [])))
            if r["missing"]:
                st.write("**Still missing:**", r["missing"])
    st.write("**Competing hypotheses**")
    st.table(pd.DataFrame({"Hypothesis": list(HYP), "Description": list(HYP.values())}))

# ---------------------------------------------------------------- 2 collection
if PAGE == 1:
    rows = [{"ID": s["id"], "Source": s["title"], "Origin": s.get("origin", ""),
             "Grade": grades[s["id"]].code + (" ✎" if grades[s["id"]].overridden else ""),
             "Reliability": ic.RELIABILITY[grades[s["id"]].reliability],
             "Credibility": ic.CREDIBILITY[grades[s["id"]].credibility],
             "Why": "; ".join(grades[s["id"]].why)} for s in S.sources]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Near-identical copies count as ONE voice, so three accounts repeating a rumour do not 'confirm' it.")

    st.markdown("#### 🚩 Credibility check (disinformation)")
    if flags:
        st.dataframe(pd.DataFrame(flags), hide_index=True, width="stretch")
    else:
        st.success("No warning signs.")

    st.markdown("#### ✎ Analyst override (human in the loop)")
    with st.form("override"):
        o1, o2, o3 = st.columns(3)
        sid = o1.selectbox("Source", [s["id"] for s in S.sources])
        rel = o2.selectbox("Reliability", list(ic.RELIABILITY), index=list(ic.RELIABILITY).index(grades[sid].reliability))
        cred = o3.selectbox("Credibility", list(ic.CREDIBILITY), index=grades[sid].credibility - 1)
        reason = st.text_input("Reason (required, goes in the audit log)")
        if st.form_submit_button("Apply override"):
            if not reason.strip():
                st.error("Give a reason: every override must be accountable.")
            else:
                S.overrides[sid] = {"reliability": rel, "credibility": cred}
                S.polished = None
                log(f"Override {sid}: {grades[sid].code} -> {rel}{cred}. Reason: {reason.strip()}")
                st.rerun()

    st.markdown("#### Raw sources")
    for s in S.sources:
        with st.expander(f"{s['id']} · {s['title']} · {grades[s['id']].code}"):
            st.caption(s.get("origin_note", ""))
            st.code(s["text"], language=None)

# ---------------------------------------------------------------- real or fake (No Time to Lie)
if PAGE == 2:
    st.caption("Side challenge *No Time to Lie*. The same evidence base that feeds the assessment is used to "
               "test each source: who said it, who confirms it, who contradicts it, and how it spread.")
    with st.expander("Check a new post or message"):
        vtxt = st.text_area("Paste the post", height=100, key="vtxt",
                            placeholder=SC.get("verify_placeholder", "Paste a post"))
        vnote = st.text_input("Where was it seen?", key="vnote", placeholder="e.g. new X account, 3 followers")
        if st.button("Verify", key="vbtn") and vtxt.strip():
            with st.spinner("Checking..."):
                S.verify_pick = ingest_pasted(vtxt, vnote)
            st.rerun()
    labels = [f"{s['id']} · {s['title']}" for s in S.sources]
    ids = [s["id"] for s in S.sources]
    default = S.get("verify_pick", "S3")
    pick_label = st.selectbox("Source to verify", labels, index=ids.index(default) if default in ids else 0)
    pick = pick_label.split(" · ")[0]
    v = ic.verify_source(pick, S.sources, grades)
    word, colour = {"LIKELY FALSE OR MISLEADING": ("FALSE", ui.RED), "LIKELY RELIABLE": ("VERIFIED", ui.OLIVE)}.get(
        v["verdict"], ("UNVERIFIED", ui.OCHRE))
    ui.verdict(word, colour, f"<b>{v['verdict']}</b><br>It is <b>{v['phia']}</b> ({ui.count(round(v['p_false'] * 100), '%')}) that this "
               f"source is false or misleading. Admiralty grade <b>{v['grade']}</b>.")
    src = next(s for s in S.sources if s["id"] == pick)
    st.code(src["text"], language=None, wrap_lines=True)
    icon = {"red": "🔴", "amber": "🟡", "green": "🟢"}
    st.dataframe(pd.DataFrame([{"": icon[x["level"]], "Signal": x["signal"], "Evidence": x["detail"],
                                "Effect": ("raises" if x["weight"] > 0 else "lowers") + " suspicion"}
                               for x in v["signals"]]), hide_index=True, width="stretch")
    corr = ic.public_correction(pick, S.sources, grades)
    if corr:
        st.markdown("#### Suggested public correction (facts from better-graded sources only)")
        ui.note(corr.replace("**What we can confirm**", "<b>What we can confirm</b>").replace("\n- ", "<br>• "))
    st.markdown("#### Verification board: every source")
    board = [ic.verify_source(s["id"], S.sources, grades) for s in S.sources]
    st.dataframe(pd.DataFrame([{"ID": b["id"], "Grade": b["grade"], "Verdict": b["verdict"],
                                "P(false)": f"{b['p_false']:.0%}", "PHIA": b["phia"]} for b in board]),
                 hide_index=True, width="stretch")

# ---------------------------------------------------------------- 3 processing
if PAGE == 3:
    decoded = [(sid, d) for sid, p in processed.items() for d in p["decoded"]]
    for sid, d in decoded:
        st.success(f"🔓 **{sid}: encoded text decoded** ({d['recipe']}): `{d['decoded']}`")
    ent_rows = []
    for s in S.sources:
        p = processed[s["id"]]
        iocs = "; ".join(f"{k}: {', '.join(v)}" for k, v in p["iocs"].items())
        ent_rows.append({"ID": s["id"], "Entities": ", ".join(p["entities"]), "IOCs": iocs,
                         "Claims": "; ".join(f"{k}={v}" for k, v in (s.get("claims") or {}).items())})
    st.dataframe(pd.DataFrame(ent_rows), hide_index=True, width="stretch")

    st.markdown("#### Timeline")
    tl = pd.DataFrame(ic.timeline(S.sources, grades))
    tl["time"] = pd.to_datetime(tl["time"], errors="coerce")
    tl["reliability"] = tl["grade"].str[0]
    fig = px.scatter(tl, x="time", y="source", color="reliability", hover_data=["event", "grade"],
                     category_orders={"reliability": list("ABCDEF")})
    fig.update_traces(marker_size=14)
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(ui.style_fig(fig), width="stretch")
    st.caption(SC.get("timeline_note", ""))

    st.markdown("#### Link analysis: shared pivots between sources")
    lk = ic.links(S.sources, processed)
    if lk:
        G = nx.Graph()
        for r in lk:
            for sid in r["sources"]:
                G.add_edge(r["pivot"], sid)
        pos = nx.spring_layout(G, seed=7)
        ex, ey = [], []
        for a, b in G.edges():
            ex += [pos[a][0], pos[b][0], None]
            ey += [pos[a][1], pos[b][1], None]
        srcs = {s["id"] for s in S.sources}
        nodes = list(G.nodes())
        net = go.Figure([
            go.Scatter(x=ex, y=ey, mode="lines", line=dict(width=1.2, color="rgba(90,200,250,.45)"), hoverinfo="skip"),
            go.Scatter(x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers+text",
                       text=nodes, textposition="top center",
                       marker=dict(size=[18 if n in srcs else 10 for n in nodes],
                                   color=[ui.AMBER if n in srcs else ui.CYAN for n in nodes],
                                   line=dict(width=2, color="rgba(255,255,255,.35)"))),
        ])
        net.update_layout(showlegend=False, height=420, margin=dict(l=10, r=10, t=10, b=10),
                          xaxis=dict(visible=False), yaxis=dict(visible=False))
        st.plotly_chart(ui.style_fig(net), width="stretch")
        st.dataframe(pd.DataFrame([{"Pivot": r["pivot"], "Seen in": ", ".join(r["sources"])} for r in lk]),
                     hide_index=True, width="stretch")

# ---------------------------------------------------------------- 4 analysis
if PAGE == 4:
    mat = []
    for s in S.sources:
        g = grades[s["id"]]
        row = {"ID": s["id"], "Grade": g.code, "Weight": f"{g.weight:.2f}"}
        row.update({h: s.get("ach", {}).get(h, "N") for h in HYP})
        row["Diagnostic"] = "yes" if s["id"] in A.diagnostic else "no"
        mat.append(row)
    df = pd.DataFrame(mat)
    colour = {"C": f"background-color: {ui.GREEN}33; color: {ui.GREEN}; font-weight: 700",
              "I": f"background-color: {ui.RED}33; color: {ui.RED}; font-weight: 700", "N": "color: #6B7A90"}
    st.dataframe(df.style.map(lambda v: colour.get(v, ""), subset=list(HYP)), hide_index=True, width="stretch")
    st.caption("C = consistent, I = inconsistent, N = neutral. Following Heuer, the strongest hypothesis is the one "
               "with the least weighted INCONSISTENT evidence. Weight = Admiralty reliability x credibility, so a "
               "rumour from a sock-puppet account barely moves the result.")
    nd = [s["id"] for s in S.sources if s["id"] not in A.diagnostic]
    if nd:
        st.write(f"**Non-diagnostic evidence** (fits every hypothesis, so it cannot help choose): {', '.join(nd)}")

    prob = pd.DataFrame({"Hypothesis": [f"{h}: {HYP[h]}" for h in HYP],
                         "Probability": [A.probabilities[h] for h in HYP],
                         "PHIA": [ic.phia_term(A.probabilities[h]) for h in HYP]})
    fig = px.bar(prob, x="Probability", y="Hypothesis", orientation="h", text="PHIA", range_x=[0, 1])
    fig.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10), yaxis_title=None)
    st.plotly_chart(ui.style_fig(fig), width="stretch")
    for sid, reasons in S.ach_reasons.items():
        with st.expander(f"AI ACH reasoning for {sid}"):
            for h, r in reasons.items():
                st.write(f"**{h}:** {r}")

# ---------------------------------------------------------------- deception stress test
if PAGE == 5:
    st.caption("Adversaries plant evidence. This test throws sources out as if they were fakes and re-runs the "
               "analysis, to find how much deception it would take to change our conclusion. It is a "
               "'Curveball check', named after the single uncorroborated source behind pre-2003 claims about "
               "Iraqi mobile weapons labs.")
    lead = ST["leading"]
    if cost:
        names = ", ".join(f"{i} ({grades[i].code})" for i in cost["sources"])
        colour = ui.RED if cost["k"] == 1 else ui.AMBER if cost["k"] == 2 else ui.GREEN
        verdict = ("FRAGILE: our call rests on one source" if cost["k"] == 1 else
                   "MODERATE: two coordinated fakes would flip it" if cost["k"] == 2 else
                   "ROBUST: a deception would have to be large and coordinated")
        ui.bigcard("DECEPTION COST", f"{cost['k']} source{'s' if cost['k'] > 1 else ''}",
                   f"<b>{verdict}</b><br>To make us conclude <b>{cost['new_leading']}: {HYP[cost['new_leading']]}</b>, "
                   f"an adversary would have to fake or plant all of: {names}.", colour)
    else:
        ui.bigcard("DECEPTION COST", f">{ST['max_k']} sources",
                   f"No combination of {ST['max_k']} or fewer fake sources changes our conclusion.", ui.GREEN)
    st.write("")
    ps = pd.DataFrame(ST["per_source"])
    ps["label"] = ps["id"] + " · " + ps["grade"]
    ps["colour"] = ps["delta"].apply(lambda d: "lowers" if d < -0.005 else ("raises" if d > 0.005 else "no change"))
    fig = px.bar(ps.iloc[::-1], x="delta", y="label", orientation="h", color="colour",
                 color_discrete_map={"lowers": ui.RED, "raises": ui.GREEN, "no change": ui.MUTED},
                 hover_data=["title", "phia_without"],
                 labels={"delta": f"Change in P({lead}) if this source were fake", "label": ""})
    fig.update_layout(height=60 + 34 * len(ps), margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    fig.update_xaxes(tickformat="+.0%")
    st.plotly_chart(ui.style_fig(fig), width="stretch")
    top = ST["per_source"][0]
    st.markdown(f"**Load-bearing source:** if **{top['id']}** ({top['title']}, {top['grade']}) turned out to be "
                f"planted, {lead} would move from {ST['p']:.0%} to **{top['p_without']:.0%} "
                f"({top['phia_without']})**. Protect and re-verify this source first.")
    st.caption("Strong sources supporting the call: " + ", ".join(ST["strong_supporters"]) +
               ". Ingest the late report in Feedback and watch the deception cost rise.")

# ---------------------------------------------------------------- 5 dissemination
if PAGE == 6:
    report = ic.build_report(SC, S.sources, grades, A, S.pirs, flags, processed)
    b1, b2 = st.columns([1, 3])
    if b1.button("Polish wording with AI", disabled=not llm.available()):
        with st.spinner(f"Asking {llm.provider()}..."):
            S.polished = llm.polish_report(report)
        log("Report wording polished by AI." if S.polished else "Polish failed; kept generated report.")
    b2.caption("Judgements, probabilities and grades come from the analysis engine. The AI only edits wording.")
    final = S.polished or report
    st.download_button("Download report (.md)", final, file_name=f"{SC.get('codename', 'case').lower()}_assessment_SYNTHETIC.md")
    with st.container(border=True):
        st.markdown(final)

# ---------------------------------------------------------------- 6 feedback
if PAGE == 7:
    ids = {s["id"] for s in S.sources}
    late = [s for s in SC["late_sources"] if s["id"] not in ids]
    if late and st.button(f"📥 Ingest late report {late[0]['id']}: {late[0]['title']}", type="primary"):
        add_source(dict(late[0]), f"+{late[0]['id']}")
        st.rerun()

    with st.expander("Paste your own new source"):
        txt = st.text_area("Source text", height=120)
        note = st.text_input("Where did it come from?", placeholder=SC.get("paste_placeholder", ""))
        if st.button("Analyse and add") and txt.strip():
            with st.spinner("Grading, extracting claims and rating it against each hypothesis..."):
                ingest_pasted(txt, note)
            st.rerun()

    hist = pd.DataFrame(S.history)
    long = hist.melt(id_vars="step", var_name="Hypothesis", value_name="Probability")
    fig = px.line(long, x="step", y="Probability", color="Hypothesis", markers=True, range_y=[0, 1])
    for y, lab in [(0.25, "unlikely"), (0.55, "likely"), (0.80, "highly likely")]:
        fig.add_hline(y=y, line_dash="dot", line_color="#5B6B80", annotation_text=lab, annotation_position="top left")
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), xaxis_title=None)
    st.plotly_chart(ui.style_fig(fig), width="stretch")

    st.markdown("#### What changed and why")
    if not S.changelog:
        st.caption("Nothing yet. Ingest the late report to see the assessment evolve.")
    for c in reversed(S.changelog):
        st.write(f"**{c['when']} · {c['what']}**")
        for line in c["changes"]:
            st.write(f"- {line}")

    st.markdown("#### Audit log")
    st.code("\n".join(S.audit), language=None)

# ---------------------------------------------------------------- turn the page
st.write("")
prev_col, mid, next_col = st.columns([1, 2, 1])
if PAGE > 0:
    prev_col.button(f"← {LABELS[PAGE - 1]}", on_click=goto, args=(PAGE - 1,), width="stretch")
mid.markdown(f"<div class='pager'>{PAGE + 1:02d} / {len(LABELS):02d}</div>", unsafe_allow_html=True)
if PAGE < len(LABELS) - 1:
    next_col.button(f"{LABELS[PAGE + 1]} →", on_click=goto, args=(PAGE + 1,), type="primary", width="stretch")
