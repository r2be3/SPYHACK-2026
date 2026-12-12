# src/spyhack/tools/intel_cycle.py
"""Intelligence-cycle engine for the "Intelligence Evolved" side challenge.

Pure Python, no Streamlit and no API calls, so it is testable and works offline.
Stages: direction -> collection (Admiralty grading, credibility checks) -> processing
(entities, IOCs, decoding, timeline) -> analysis (ACH + PHIA) -> dissemination (BLUF)
-> feedback (re-assessment when new evidence arrives).

Self-test:  python -m src.spyhack.tools.intel_cycle
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from src.spyhack.tools.ciphers import auto_solve
from src.spyhack.tools.ioc import extract_iocs
from src.spyhack.tools.phish import phia_term

ROOT = Path(__file__).resolve().parents[3]
SCENARIO_PATH = ROOT / "data" / "intel_scenario" / "gantry_SYNTHETIC.json"

# ---------------------------------------------------------------- Admiralty Code
RELIABILITY = {
    "A": "Completely reliable", "B": "Usually reliable", "C": "Fairly reliable",
    "D": "Not usually reliable", "E": "Unreliable", "F": "Reliability cannot be judged",
}
CREDIBILITY = {
    1: "Confirmed by other sources", 2: "Probably true", 3: "Possibly true",
    4: "Doubtful", 5: "Improbable", 6: "Truth cannot be judged",
}
# Default source reliability by origin type. The analyst can override any grade.
ORIGIN_RELIABILITY = {
    "official_log": "A", "law_enforcement": "B", "vendor_statement": "B",
    "threat_intel_vendor": "C", "internal_artefact": "C", "email_artefact": "C",
    "news_outlet": "C", "social_media_named": "D",
    "social_media_anonymous": "F", "social_media_new_account": "E", "unknown": "F",
}
ORIGIN_TYPES = list(ORIGIN_RELIABILITY)
_R_RANK = {k: i for i, k in enumerate("ABCDEF")}
R_WEIGHT = {"A": 1.0, "B": 0.85, "C": 0.6, "D": 0.35, "E": 0.15, "F": 0.15}
C_WEIGHT = {1: 1.0, 2: 0.85, 3: 0.6, 4: 0.3, 5: 0.1, 6: 0.4}


def load_scenario(path: Path = SCENARIO_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def list_scenarios() -> dict[str, Path]:
    """Every case file in data/intel_scenario, by display name. GANTRY first (the main demo)."""
    paths = sorted(SCENARIO_PATH.parent.glob("*_SYNTHETIC.json"), key=lambda p: (p != SCENARIO_PATH, p.name))
    return {load_scenario(p)["name"]: p for p in paths}


def _norm(v) -> str:
    return re.sub(r"\s+", " ", str(v).strip().lower())


# ---------------------------------------------------------------- collection: credibility checks
def _shingles(text: str, n: int = 5) -> set[str]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(words[i:i + n]) for i in range(max(1, len(words) - n + 1))}


def jaccard(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def duplicate_clusters(sources: list[dict], threshold: float = 0.6) -> list[list[str]]:
    """Groups of sources whose text is near-identical (copy-paste amplification)."""
    parent = {s["id"]: s["id"] for s in sources}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, a in enumerate(sources):
        for b in sources[i + 1:]:
            if jaccard(a["text"], b["text"]) >= threshold:
                parent[find(a["id"])] = find(b["id"])
    groups: dict[str, list[str]] = {}
    for s in sources:
        groups.setdefault(find(s["id"]), []).append(s["id"])
    return [g for g in groups.values() if len(g) > 1]


@dataclass
class Grade:
    reliability: str
    credibility: int
    corroborated_by: list[str] = field(default_factory=list)
    contradicted_by: list[str] = field(default_factory=list)
    echoes: list[str] = field(default_factory=list)   # near-copies: not independent
    why: list[str] = field(default_factory=list)
    overridden: bool = False

    @property
    def code(self) -> str:
        return f"{self.reliability}{self.credibility}"

    @property
    def weight(self) -> float:
        return R_WEIGHT[self.reliability] * C_WEIGHT[self.credibility]


def grade_sources(sources: list[dict], overrides: dict | None = None) -> dict[str, Grade]:
    """Suggest an Admiralty grade for every source.

    Reliability comes from the origin type. Credibility comes from how the source's
    claims compare with other sources: confirmations count only from INDEPENDENT
    sources (near-duplicate copies are one voice, not three).
    """
    overrides = overrides or {}
    clusters = duplicate_clusters(sources)
    cluster_of = {sid: set(c) for c in clusters for sid in c}

    rel = {}
    for s in sources:
        o = overrides.get(s["id"], {})
        rel[s["id"]] = o.get("reliability") or ORIGIN_RELIABILITY.get(s.get("origin", "unknown"), "F")

    grades: dict[str, Grade] = {}
    for s in sources:
        sid, r = s["id"], rel[s["id"]]
        echoes = sorted(cluster_of.get(sid, set()) - {sid})
        g = Grade(reliability=r, credibility=6, echoes=echoes)
        claims = s.get("claims", {}) or {}
        for other in sources:
            if other["id"] == sid or other["id"] in echoes:
                continue
            for k, v in (other.get("claims") or {}).items():
                if k in claims:
                    (g.corroborated_by if _norm(v) == _norm(claims[k]) else g.contradicted_by).append(other["id"])
        g.corroborated_by = sorted(set(g.corroborated_by))
        g.contradicted_by = sorted(set(g.contradicted_by))
        stronger = [o for o in g.contradicted_by if _R_RANK[rel[o]] < _R_RANK[r]]
        if stronger:
            g.credibility = 5
            g.why.append(f"Contradicted by more reliable source(s) {', '.join(stronger)}")
        elif g.contradicted_by and not g.corroborated_by:
            g.credibility = 4
            g.why.append(f"Contradicted by {', '.join(g.contradicted_by)}")
        elif len(g.corroborated_by) >= 2:
            g.credibility = 1
            g.why.append(f"Confirmed by independent sources {', '.join(g.corroborated_by)}")
        elif len(g.corroborated_by) == 1:
            g.credibility = 2
            g.why.append(f"Supported by {g.corroborated_by[0]}")
        elif claims:
            g.credibility = 3
            g.why.append("Not yet corroborated or contradicted")
        else:
            g.why.append("No checkable claims")
        if echoes:
            g.why.append(f"Near-identical text to {', '.join(echoes)}: treated as ONE voice (possible coordinated amplification)")
        o = overrides.get(sid, {})
        if o.get("credibility"):
            g.credibility = int(o["credibility"])
            g.overridden = True
            g.why.append("Analyst override")
        if o.get("reliability"):
            g.overridden = True
        grades[sid] = g
    return grades


def credibility_flags(sources: list[dict], grades: dict[str, Grade]) -> list[dict]:
    """Disinformation warning signs, one row per finding."""
    flags = []
    for cluster in duplicate_clusters(sources):
        flags.append({"type": "Coordinated amplification", "sources": ", ".join(cluster),
                      "detail": f"{len(cluster)} accounts posted near-identical text. Counted as one source."})
    by_key: dict[str, dict[str, list[str]]] = {}
    for s in sources:
        for k, v in (s.get("claims") or {}).items():
            by_key.setdefault(k, {}).setdefault(_norm(v), []).append(s["id"])
    for k, values in by_key.items():
        if len(values) < 2:
            continue
        best = lambda ids: min(_R_RANK[grades[i].reliability] for i in ids)  # noqa: E731
        parts = [f"'{v}' per {', '.join(f'{i} ({grades[i].code})' for i in ids)}"
                 for v, ids in sorted(values.items(), key=lambda kv: best(kv[1]))]
        flags.append({"type": "Contradiction", "sources": ", ".join(i for ids in values.values() for i in ids),
                      "detail": f"{k}: " + " vs ".join(parts)})
    new_acc = [s["id"] for s in sources if s.get("origin") == "social_media_new_account"]
    if new_acc:
        flags.append({"type": "Newly created accounts", "sources": ", ".join(new_acc),
                      "detail": "Recently created accounts with little history (see origin notes)."})
    emotive = [s["id"] for s in sources if manipulation_markers(s["text"])]
    if emotive:
        flags.append({"type": "Emotive / urgency language", "sources": ", ".join(emotive),
                      "detail": "Classic disinformation markers: urgency, cover-up claims, requests to share."})
    return flags


# ---------------------------------------------------------------- "No Time to Lie": is it real?
_MARKERS = [
    ("Urgency", r"\b(breaking|urgent|right now|before (this|it) gets deleted|act now)\b"),
    ("Share request", r"\b(share|retweet|repost|spread the word)\b"),
    ("Cover-up / conspiracy framing", r"\b(cover(ing|ed)?[- ](it )?up|they don'?t want you|mainstream media won'?t|hiding the truth)\b"),
    ("Vague insider authority", r"\b(insiders?|sources say|a friend who works|someone at)\b"),
    ("Shouting (CAPS words)", r"\b[A-Z]{5,}\b"),
    ("Excessive punctuation", r"[!?]{2,}"),
]


def manipulation_markers(text: str) -> list[dict]:
    """Rhetorical red flags common in disinformation. They raise suspicion; they prove nothing."""
    out = []
    for name, pat in _MARKERS:
        if name.startswith("Shouting"):
            caps = re.findall(pat, text)
            if len(caps) >= 2:
                out.append({"technique": name, "quote": " ".join(caps[:3])})
            continue
        m = re.search(pat, text, re.I)
        if m:
            out.append({"technique": name, "quote": m.group(0)})
    return out


def verify_source(sid: str, sources: list[dict], grades: dict[str, Grade]) -> dict:
    """Decide how far one source can be believed, with every reason shown.

    Each signal adds to (or subtracts from) a log-odds score that the content is false or
    misleading; the result is expressed on the PHIA yardstick.
    """
    by_id = {s["id"]: s for s in sources}
    s, g = by_id[sid], grades[sid]
    signals = []

    def add(name, level, detail, w):
        signals.append({"signal": name, "level": level, "detail": detail, "weight": w})

    r_w = {"A": -1.5, "B": -1.0, "C": -0.3, "D": 0.4, "E": 0.8, "F": 0.6}[g.reliability]
    add("Source reliability", "red" if r_w > 0 else "green" if r_w < -0.5 else "amber",
        f"{g.reliability}: {RELIABILITY[g.reliability]} ({s.get('origin', 'unknown')})", r_w)
    if g.corroborated_by:
        add("Independent corroboration", "green", f"Agrees with {', '.join(g.corroborated_by)}",
            -0.8 * len(g.corroborated_by))
    else:
        add("Independent corroboration", "amber", "No independent source confirms it", 0.3)
    stronger = [o for o in g.contradicted_by if _R_RANK[grades[o].reliability] < _R_RANK[g.reliability]]
    if stronger:
        details = []
        for k, v in (s.get("claims") or {}).items():
            for o in stronger:
                ov = (by_id[o].get("claims") or {}).get(k)
                if ov is not None and _norm(ov) != _norm(v):
                    details.append(f"{k}: says '{v}', {o} ({grades[o].code}) says '{ov}'")
        add("Contradicted by stronger sources", "red", "; ".join(details), 1.2 * len(stronger))
    if g.echoes:
        add("Copy-paste amplification", "red",
            f"Near-identical text also posted by {', '.join(g.echoes)}: one voice made to look like many", 1.0)
    if s.get("origin") == "social_media_new_account":
        add("New account", "red", s.get("origin_note", "Recently created account"), 0.7)
    marks = manipulation_markers(s["text"])
    if marks:
        add("Manipulation language", "red" if len(marks) >= 3 else "amber",
            "; ".join(f"{m['technique']} (\"{m['quote']}\")" for m in marks), 0.3 * len(marks))
    for m in s.get("llm_markers", []) or []:
        add("AI-spotted technique", "amber", f"{m['technique']}: \"{m['quote']}\"", 0.2)
    if not (s.get("claims") or {}):
        add("Checkable claims", "amber", "Nothing in it can be checked against other sources", 0.2)

    logit = sum(x["weight"] for x in signals)
    p_false = min(0.99, max(0.01, 1 / (1 + math.exp(-logit))))  # never claim certainty
    if p_false >= 0.55:
        verdict = "LIKELY FALSE OR MISLEADING"
    elif p_false <= 0.25:
        verdict = "LIKELY RELIABLE"
    else:
        verdict = "UNVERIFIED: TREAT WITH CAUTION"
    return {"id": sid, "verdict": verdict, "p_false": p_false, "phia": phia_term(p_false),
            "signals": signals, "grade": g.code}


def public_correction(sid: str, sources: list[dict], grades: dict[str, Grade]) -> str:
    """A short, factual counter-message built only from better-graded sources."""
    by_id = {s["id"]: s for s in sources}
    s, g = by_id[sid], grades[sid]
    lines = []
    for k, v in (s.get("claims") or {}).items():
        better = [o for o in sources if o["id"] != sid and k in (o.get("claims") or {})
                  and _norm(o["claims"][k]) != _norm(v)
                  and _R_RANK[grades[o["id"]].reliability] < _R_RANK[g.reliability]]
        if better:
            best = min(better, key=lambda o: _R_RANK[grades[o["id"]].reliability])
            lines.append(f"- Claim: {k.replace('_', ' ')} = '{v}'. Verified: '{best['claims'][k]}' "
                         f"({best['title']}, graded {grades[best['id']].code}).")
    if not lines:
        return ""
    return "**What we can confirm**\n" + "\n".join(lines)


# ---------------------------------------------------------------- processing
_BLOB = re.compile(r"\b[A-Za-z0-9+/]{24,}={0,2}")


def decode_blobs(text: str) -> list[dict]:
    """Find encoded-looking strings and try to decode them with the cipher solver."""
    out = []
    for m in _BLOB.finditer(text):
        blob = m.group(0)
        if re.fullmatch(r"[0-9a-fA-F]+", blob):   # hashes are IOCs, not ciphertext
            continue
        best = auto_solve(blob, depth=3, top=1)[0]
        if best.steps:
            out.append({"encoded": blob, "decoded": best.plaintext, "recipe": best.recipe})
    return out


def process_source(s: dict, gazetteer: list[str] | None = None) -> dict:
    iocs = {k: v for k, v in extract_iocs(s["text"]).items() if v}
    ents = list(s.get("entities", []))
    for name in gazetteer or []:
        if name.lower() in s["text"].lower() and name not in ents:
            ents.append(name)
    return {"iocs": iocs, "entities": ents, "decoded": decode_blobs(s["text"])}


def build_gazetteer(sources: list[dict], known: list[str] | None = None) -> list[str]:
    """Names worth tracking across sources: accounts, handles, plus the case's known names."""
    names = set()
    for s in sources:
        names.update(re.findall(r"@\w{3,}", s["text"]))
        names.update(re.findall(r"\b[a-z]+_[a-z_]+\b", s["text"]))
        for k in known or []:
            if re.search(rf"\b{re.escape(k)}\b", s["text"]):
                names.add(k)
    return sorted(names)


def links(sources: list[dict], processed: dict[str, dict]) -> list[dict]:
    """Shared entities/IOCs between sources: the pivots an analyst should notice."""
    index: dict[str, set[str]] = {}
    for s in sources:
        p = processed[s["id"]]
        for e in p["entities"]:
            index.setdefault(e, set()).add(s["id"])
        for vals in p["iocs"].values():
            for v in vals:
                index.setdefault(v, set()).add(s["id"])
    return sorted(({"pivot": k, "sources": sorted(v)} for k, v in index.items() if len(v) > 1),
                  key=lambda r: (-len(r["sources"]), r["pivot"]))


def timeline(sources: list[dict], grades: dict[str, Grade]) -> list[dict]:
    rows = [{"time": s.get("event_time") or s.get("collected"), "source": s["id"], "event": s.get("event", s["title"]),
             "grade": grades[s["id"]].code} for s in sources]
    return sorted(rows, key=lambda r: r["time"] or "")


# ---------------------------------------------------------------- analysis: ACH
ACH_SCORE = {"C": 1.0, "N": 0.0, "I": -1.0}


@dataclass
class Assessment:
    probabilities: dict[str, float]
    inconsistency: dict[str, float]
    leading: str
    phia: str
    diagnostic: list[str]          # sources that discriminate between hypotheses


def assess(hypotheses: dict[str, str], sources: list[dict], grades: dict[str, Grade],
           alpha: float = 1.6, beta: float = 0.25) -> Assessment:
    """Analysis of Competing Hypotheses, weighted by Admiralty grade.

    Heuer: the best hypothesis is the one with the LEAST weighted inconsistent evidence.
    We turn that into a rough probability with a softmax so it can be expressed on the
    PHIA yardstick. The numbers are an aid to judgement, not a measurement.
    """
    inc = {h: 0.0 for h in hypotheses}
    con = {h: 0.0 for h in hypotheses}
    diagnostic = []
    for s in sources:
        w = grades[s["id"]].weight
        ratings = s.get("ach", {})
        if len({ratings.get(h, "N") for h in hypotheses}) > 1:
            diagnostic.append(s["id"])
        for h in hypotheses:
            r = ratings.get(h, "N")
            if r == "I":
                inc[h] += w
            elif r == "C":
                con[h] += w
    logits = {h: -alpha * inc[h] + beta * con[h] for h in hypotheses}
    m = max(logits.values())
    exp = {h: math.exp(v - m) for h, v in logits.items()}
    z = sum(exp.values())
    probs = {h: exp[h] / z for h in hypotheses}
    leading = max(probs, key=probs.get)
    return Assessment(probs, inc, leading, phia_term(probs[leading]), diagnostic)


# ---------------------------------------------------------------- deception stress test
def stress_test(hypotheses: dict[str, str], sources: list[dict], grades: dict[str, Grade],
                max_k: int = 5) -> dict:
    """"What if we are being played?" Remove sources as if they were planted, and re-run ACH.

    - per_source: how the leading hypothesis moves when each single source is thrown out.
    - deception_cost: the SMALLEST set of sources an adversary would have to fake for us
      to reach a different conclusion (a Curveball check: one-source conclusions are fragile).
    """
    from itertools import combinations

    base = assess(hypotheses, sources, grades)
    lead, p0 = base.leading, base.probabilities[base.leading]
    rows = []
    for s in sources:
        rest = [x for x in sources if x["id"] != s["id"]]
        a = assess(hypotheses, rest, grades)
        rows.append({"id": s["id"], "grade": grades[s["id"]].code, "title": s["title"],
                     "p_without": a.probabilities[lead], "delta": a.probabilities[lead] - p0,
                     "phia_without": phia_term(a.probabilities[lead]), "leading_without": a.leading})
    rows.sort(key=lambda r: r["delta"])
    cost = None
    ids = [s["id"] for s in sources]
    for k in range(1, min(max_k, len(ids) - 1) + 1):
        best = None
        for combo in combinations(ids, k):
            rest = [x for x in sources if x["id"] not in combo]
            a = assess(hypotheses, rest, grades)
            if a.leading != lead:
                margin = a.probabilities[a.leading] - a.probabilities[lead]
                if best is None or margin > best["margin"]:
                    best = {"sources": list(combo), "new_leading": a.leading,
                            "new_p": a.probabilities[a.leading], "margin": margin}
        if best:
            cost = {"k": k, **best}
            break
    supporters = [s["id"] for s in sources if s.get("ach", {}).get(lead) == "C" and grades[s["id"]].weight >= 0.3]
    return {"leading": lead, "p": p0, "per_source": rows, "deception_cost": cost,
            "strong_supporters": supporters, "max_k": max_k}


# ---------------------------------------------------------------- direction: gaps
def pir_status(pirs: list[dict], sources: list[dict]) -> list[dict]:
    have = {k for s in sources for k in (s.get("claims") or {})}
    rows = []
    for p in pirs:
        keys = p.get("claim_keys", [])
        got = [k for k in keys if k in have]
        status = "Answered" if keys and len(got) == len(keys) else ("Partial" if got else "GAP")
        rows.append({"id": p["id"], "question": p["question"], "status": status,
                     "missing": ", ".join(k for k in keys if k not in have)})
    return rows


# ---------------------------------------------------------------- dissemination
def build_report(sc: dict, sources: list[dict], grades: dict[str, Grade], a: Assessment,
                 pirs: list[dict], flags: list[dict], processed: dict[str, dict]) -> str:
    hyp = sc["hypotheses"]
    lead = a.leading
    p = a.probabilities[lead]
    ranked = sorted(hyp, key=lambda h: -a.probabilities[h])
    lines = [f"### INTELLIGENCE ASSESSMENT: {sc['name']}",
             "_SYNTHETIC EXERCISE. Generated by the Intel Cycle Desk; reviewed by a human analyst before release._", "",
             "#### BLUF",
             f"It is **{a.phia}** ({p:.0%}) that {sc.get('bluf_lead', 'the incident was caused by')}: "
             f"**{hyp[lead]}** ({lead}).", ""]
    follow = [(s["id"], d["decoded"]) for s in sources for d in processed[s["id"]]["decoded"]]
    if follow:
        sid, txt = follow[0]
        lines.append(f"A decoded note ({sid}, graded {grades[sid].code}) reads _\"{txt}\"_, which indicates a "
                     "possible follow-on action. Treat a repeat within 72 hours as a **realistic possibility** "
                     "until it is corroborated.")
        lines.append("")
    lines.append("#### Key judgements")
    for i, h in enumerate(ranked, 1):
        lines.append(f"{i}. **{h}: {hyp[h]}**: {phia_term(a.probabilities[h])} ({a.probabilities[h]:.0%}); "
                     f"weighted inconsistent evidence {a.inconsistency[h]:.2f}.")
    lines += ["", "#### Evidence (facts, with Admiralty grade)"]
    for s in sources:
        g = grades[s["id"]]
        tag = " (analyst override)" if g.overridden else ""
        lines.append(f"- **[{s['id']} | {g.code}{tag}]** {s.get('event', s['title'])}")
    if flags:
        lines += ["", "#### Credibility warnings (disinformation check)"]
        for f in flags:
            lines.append(f"- **{f['type']}** ({f['sources']}): {f['detail']}")
    gaps = [r for r in pir_status(pirs, sources) if r["status"] != "Answered"]
    lines += ["", "#### Intelligence gaps"]
    lines += [f"- {r['id']} ({r['status']}): {r['question']} Missing: {r['missing']}" for r in gaps] or ["- None open."]
    lines += ["", "#### Assumptions"] + [f"- {x}" for x in sc.get("assumptions", [])]
    lines += ["", "#### What would change this assessment",
              f"- Evidence inconsistent with {lead} from an A or B graded source.",
              f"- {sc.get('would_change', {}).get(lead, 'New evidence from an independent, well-graded source.')}",
              "", "_Probability language follows the UK PHIA Probability Yardstick. "
              "Source grades follow the Admiralty Code (NATO AJP-2.1)._"]
    return "\n".join(lines)


def diff_assessments(before: Assessment, after: Assessment, hyp: dict[str, str]) -> list[str]:
    out = []
    for h in hyp:
        b, a = before.probabilities[h], after.probabilities[h]
        if abs(a - b) >= 0.02:
            arrow = "up" if a > b else "down"
            out.append(f"{h} {arrow}: {b:.0%} ({phia_term(b)}) -> {a:.0%} ({phia_term(a)})")
    if before.leading != after.leading:
        out.append(f"Leading hypothesis changed: {before.leading} -> {after.leading}")
    return out


def run_all(sc: dict, sources: list[dict], overrides: dict | None = None, pirs: list[dict] | None = None):
    grades = grade_sources(sources, overrides)
    gaz = build_gazetteer(sources, sc.get("gazetteer"))
    processed = {s["id"]: process_source(s, gaz) for s in sources}
    a = assess(sc["hypotheses"], sources, grades)
    flags = credibility_flags(sources, grades)
    pirs = pirs if pirs is not None else sc["cached_direction"]["pirs"]
    return grades, processed, a, flags, pirs


if __name__ == "__main__":
    sc = load_scenario()
    srcs = sc["sources"]
    grades, processed, a, flags, pirs = run_all(sc, srcs)
    for s in srcs:
        g = grades[s["id"]]
        print(f"{s['id']} {g.code}  {'; '.join(g.why)}")
    print("Before S9:", {h: f"{p:.0%}" for h, p in a.probabilities.items()}, a.leading, a.phia)
    print("Gaps:", [(r["id"], r["status"]) for r in pir_status(pirs, srcs)])
    print("Decoded:", [d["decoded"] for p in processed.values() for d in p["decoded"]])
    srcs2 = srcs + sc["late_sources"]
    g2, p2, a2, f2, _ = run_all(sc, srcs2)
    print("After S9: ", {h: f"{p:.0%}" for h, p in a2.probabilities.items()}, a2.leading, a2.phia)
    print("Change log:", diff_assessments(a, a2, sc["hypotheses"]))
    # expected: S3/S4/S5 graded E/F 5 and flagged as one voice; H1 leads before S9 as a
    # realistic possibility and becomes likely or highly likely after S9.
