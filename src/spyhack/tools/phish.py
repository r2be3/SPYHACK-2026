# src/spyhack/tools/phish.py
"""Phishing triage engine for NCSC Problem Book CC4: "How do we make phishing a thing of the past?"

Idea: the computer, not the user, decides whether a message is suspicious, and it explains why.
Every signal is transparent (evidence + weight + MITRE ATT&CK ID), the overall score is a
noisy-OR of the signals, and the result is expressed on the UK PHIA probability yardstick
with a recommended action and a human-review band.

Standard library only. Usage:
    from src.spyhack.tools.phish import analyse_email
    report = analyse_email(raw_eml_text, protected_domains=["northbridge-uni.example"])
    print(report.verdict, report.probability, report.phia)

Self-test:  python -m src.spyhack.tools.phish
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from email import policy
from email.parser import Parser
from email.utils import getaddresses, parseaddr
from html.parser import HTMLParser
from urllib.parse import urlparse

from .ioc import defang, extract_iocs

# ---------------------------------------------------------------- configuration
DEFAULT_PROTECTED = ["northbridge-uni.example", "paypal.com", "microsoft.com", "gov.uk", "hmrc.gov.uk"]
MULTI_PART_SUFFIXES = {"co.uk", "ac.uk", "gov.uk", "org.uk", "com.au", "co.jp"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rebrand.ly", "cutt.ly"}
RISKY_EXT = {"exe", "scr", "js", "jse", "vbs", "vbe", "wsf", "hta", "bat", "cmd", "ps1", "lnk", "iso", "img",
             "vhd", "msi", "jar", "docm", "xlsm", "pptm", "html", "htm", "svg", "one", "zip", "rar", "7z"}
HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "7": "t", "@": "a", "$": "s"})

LANGUAGE_CUES = {
    "urgency": (r"\b(urgent(ly)?|immediately|within 24 hours|action required|final (notice|warning)|"
                r"account (will be )?(suspended|locked|closed)|expires? today|(process|pay) (this|it) today|as soon as possible|asap|now overdue)\b"),
    "credentials": (r"\b(verify your (account|identity|password)|confirm your (password|login|details)|"
                    r"log ?in to (avoid|keep|restore)|re-?enter your|update your (password|credentials)|"
                    r"password (expir|reset))"),
    "payment_change": (r"\b(new bank (details|account)|updated? (bank|payment) details|change of (bank|account)|"
                       r"sort code|iban|wire transfer|outstanding invoice|overdue (invoice|payment))\b"),
    "gift_cards": r"\b(gift ?cards?|itunes cards?|steam cards?|google play cards?)\b",
    "secrecy": r"\b(keep this (confidential|between us)|don'?t tell|do not discuss|i'?m in a meeting)\b",
}


# ---------------------------------------------------------------- data classes
@dataclass
class Signal:
    key: str
    title: str
    weight: int            # 0-100: how much this signal alone raises the chance of phishing
    evidence: str
    attack: str = ""       # MITRE ATT&CK technique ID
    category: str = ""     # sender / content / links / attachments


@dataclass
class Report:
    subject: str
    sender: str
    probability: float
    phia: str
    verdict: str
    action: str
    signals: list[Signal] = field(default_factory=list)
    links: list[dict] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)
    iocs: dict = field(default_factory=dict)
    headers: dict = field(default_factory=dict)

    @property
    def score(self) -> int:
        return round(self.probability * 100)

    def bluf(self) -> str:
        top = sorted(self.signals, key=lambda s: -s.weight)[:3]
        reasons = "; ".join(s.title.lower() for s in top) or "no suspicious signals found"
        return (f"BLUF: This message is **{self.phia}** ({self.score}%) to be phishing. "
                f"Recommended action: **{self.verdict}**. Main reasons: {reasons}.")

    def brief_markdown(self) -> str:
        lines = [f"# Phishing triage brief: {self.subject or '(no subject)'}", "", self.bluf(), "",
                 "## Key judgements",
                 f"- Assessment: {self.phia} ({self.score}%) that this is a malicious or phishing message.",
                 f"- Action: {self.action}",
                 "", "## Evidence (signals)", "| Signal | Weight | ATT&CK | Evidence |", "|---|---|---|---|"]
        for s in sorted(self.signals, key=lambda s: -s.weight):
            lines.append(f"| {s.title} | {s.weight} | {s.attack} | {s.evidence.replace('|', '/')} |")
        if not self.signals:
            lines.append("| none | 0 | | |")
        lines += ["", "## Indicators (defanged)"]
        for t, vals in self.iocs.items():
            for v in vals:
                lines.append(f"- {t}: `{defang(v) if t in {'url', 'domain', 'ipv4', 'email'} else v}`")
        lines += ["", "## Gaps and limitations",
                  "- Rule-based heuristics on headers and content only; no sandboxing, URL detonation or reputation feeds.",
                  "- Authentication results are taken from the receiving server's header and not re-verified.",
                  "- A trusted but compromised account would pass sender checks; content signals carry that case.",
                  "", "_Generated by Team Chaos phishing triage (SpyHack 2026). Human review required before user-facing action._"]
        return "\n".join(lines)


# ---------------------------------------------------------------- helpers
def registrable(domain: str) -> str:
    """Approximate registrable domain: mail.login.example.co.uk -> example.co.uk"""
    parts = domain.lower().strip(".").split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in MULTI_PART_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _label(domain: str) -> str:
    """Brand label of a domain: northbridge-uni.example -> northbridge-uni"""
    reg = registrable(domain)
    for suf in MULTI_PART_SUFFIXES:
        if reg.endswith("." + suf):
            return reg[: -len(suf) - 1]
    return reg.rsplit(".", 1)[0]


def levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def lookalike(domain: str, protected: list[str]) -> str | None:
    """Return the protected domain that `domain` imitates, or None. Exact matches are not lookalikes."""
    if not domain:
        return None
    d = domain.lower()
    reg = registrable(d)
    for p in protected:
        p = p.lower()
        if reg == registrable(p) or d == p or d.endswith("." + p):
            return None
    for p in protected:
        p = p.lower()
        pl, dl = _label(p), _label(d)
        if d.startswith("xn--") or ".xn--" in d:
            return p if levenshtein(dl, pl) <= 3 else None
        if dl.translate(HOMOGLYPHS).replace("rn", "m").replace("vv", "w") == pl:
            return p
        if len(pl) >= 5 and 0 < levenshtein(dl, pl) <= max(1, len(pl) // 6):
            return p
        # brand stuffed into another domain: paypal.com.secure-login.example, northbridge-uni-login.example
        if len(pl) >= 5 and (pl in d.split(".")[:-2] or (pl in dl and dl != pl)):
            return p
    return None


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[dict] = []
        self._href = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append({"href": self._href.strip(), "text": "".join(self._text).strip()})
            self._href = None


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def _parse(raw: str):
    msg = Parser(policy=policy.default).parsestr(raw)
    text_parts, html_parts, attachments = [], [], []
    for part in msg.walk():
        if part.is_multipart():
            continue
        fname = part.get_filename()
        ctype = part.get_content_type()
        if fname or part.get_content_disposition() == "attachment":
            attachments.append(fname or f"(unnamed {ctype})")
            continue
        try:
            content = part.get_content()
        except (LookupError, ValueError):
            content = part.get_payload(decode=True) or b""
            content = content.decode("utf-8", errors="replace") if isinstance(content, bytes) else str(content)
        if ctype == "text/html":
            html_parts.append(content)
        elif ctype.startswith("text/"):
            text_parts.append(content)
    return msg, "\n".join(text_parts), "\n".join(html_parts), attachments


def _domain_of(addr: str) -> str:
    return addr.rsplit("@", 1)[-1].lower().strip(">") if "@" in addr else ""


# ---------------------------------------------------------------- the analyser
def analyse_email(raw: str, protected_domains: list[str] | None = None) -> Report:
    protected = [p.strip().lower() for p in (protected_domains or DEFAULT_PROTECTED) if p.strip()]
    msg, text, html, attachments = _parse(raw)
    sig: list[Signal] = []

    def add(key, title, weight, evidence, attack="", category=""):
        sig.append(Signal(key, title, weight, evidence, attack, category))

    # ---- sender checks
    from_name, from_addr = parseaddr(str(msg.get("From", "")))
    from_dom = _domain_of(from_addr)
    reply_to = [a for _, a in getaddresses([str(msg.get("Reply-To", ""))]) if a]
    return_path = parseaddr(str(msg.get("Return-Path", "")))[1]
    auth = str(msg.get("Authentication-Results", "")).lower()

    for mech, weight in (("dmarc", 30), ("spf", 15), ("dkim", 15)):
        m = re.search(rf"\b{mech}=(\w+)", auth)
        if m and m.group(1) in {"fail", "softfail", "permerror"}:
            add(f"{mech}_fail", f"{mech.upper()} check failed", weight,
                f"Authentication-Results says {mech}={m.group(1)}", "T1566", "sender")
    if not auth and from_dom:
        add("no_auth", "No email authentication results", 10,
            "No Authentication-Results header, so the sender cannot be verified", "T1566", "sender")

    la = lookalike(from_dom, protected)
    if la:
        add("lookalike_sender", "Sender domain imitates a trusted domain", 45,
            f"{defang(from_dom)} looks like {la}", "T1656", "sender")

    name_l = from_name.lower()
    for p in protected:
        brand = _label(p).replace("-", " ")
        if (p in name_l or (len(brand) >= 5 and brand in name_l.replace("-", " "))) and \
                registrable(from_dom) != registrable(p):
            add("display_name_spoof", "Display name claims a trusted organisation", 35,
                f'Name "{from_name}" but address is {defang(from_addr)}', "T1656", "sender")
            break

    for r in reply_to:
        if from_dom and registrable(_domain_of(r)) != registrable(from_dom):
            add("reply_to_mismatch", "Replies go to a different domain", 25,
                f"From {defang(from_dom)} but Reply-To {defang(r)}", "T1566", "sender")
            break
    if return_path and from_dom and registrable(_domain_of(return_path)) != registrable(from_dom):
        add("return_path_mismatch", "Bounce address differs from sender", 8,
            f"Return-Path {defang(return_path)}", "T1566", "sender")

    # ---- links
    lp = _LinkParser()
    lp.feed(html or "")
    links = lp.links[:]
    known = {l["href"] for l in links}
    for u in extract_iocs(text, do_refang=False)["url"]:
        if u not in known:
            links.append({"href": u, "text": ""})

    flagged_hosts = set()
    for l in links:
        href, host = l["href"], _host(l["href"])
        if not host:
            continue
        shown = re.search(r"(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,24})", l["text"].lower())
        if shown and registrable(shown.group(1)) != registrable(host):
            add("link_text_mismatch", "Link text hides a different destination", 35,
                f'Shows "{l["text"][:60]}" but goes to {defang(host)}', "T1566.002", "links")
        if host in flagged_hosts:
            continue
        flagged_hosts.add(host)
        if re.fullmatch(r"[\d.]+", host):
            add("ip_link", "Link points to a raw IP address", 25, defang(href), "T1566.002", "links")
        if registrable(host) in SHORTENERS:
            add("shortener", "Link uses a URL shortener", 10, defang(href), "T1566.002", "links")
        if "xn--" in host:
            add("punycode", "Link uses punycode (possible homoglyph domain)", 30, defang(host), "T1566.002", "links")
        la = lookalike(host, protected)
        if la:
            add("lookalike_link", "Link domain imitates a trusted domain", 45,
                f"{defang(host)} looks like {la}", "T1566.002", "links")
        if urlparse(href).scheme == "http" and re.search(r"login|sign|verify|account|password", href, re.I):
            add("http_login", "Login-style link without HTTPS", 10, defang(href), "T1566.002", "links")

    # ---- attachments
    for a in attachments:
        parts = a.lower().split(".")
        ext = parts[-1] if len(parts) > 1 else ""
        if len(parts) >= 3 and parts[-2] in {"pdf", "doc", "docx", "xls", "xlsx", "jpg", "png", "txt"}:
            add("double_ext", "Attachment has a disguised double extension", 60, a, "T1566.001", "attachments")
        elif ext in RISKY_EXT:
            add("risky_attachment", f"Risky attachment type (.{ext})", 35, a, "T1566.001", "attachments")

    # ---- language
    body = f"{msg.get('Subject', '')}\n{text}\n{re.sub(r'<[^>]+>', ' ', html)}"
    weights = {"urgency": 15, "credentials": 25, "payment_change": 30, "gift_cards": 30, "secrecy": 20}
    titles = {"urgency": "Pressure / urgency language", "credentials": "Asks for credentials or login",
              "payment_change": "Asks to change payment details (BEC pattern)",
              "gift_cards": "Gift-card request (common scam)", "secrecy": "Asks for secrecy or bypassing process"}
    attack = {"credentials": "T1598.003", "payment_change": "T1656", "gift_cards": "T1656"}
    for key, pat in LANGUAGE_CUES.items():
        pat = pat.replace(" ", r"\s+")  # phrases may wrap across lines
        hits = sorted({re.sub(r"\s+", " ", m.group(0).strip()) for m in re.finditer(pat, body, re.I)})
        if hits:
            add(key, titles[key], weights[key], ", ".join(f'"{h}"' for h in hits[:4]),
                attack.get(key, "T1566"), "content")

    # ---- combine (noisy-OR of independent signals; transparent and monotonic)
    p_clean = 1.0
    for s in sig:
        p_clean *= 1 - s.weight / 100
    prob = round(1 - p_clean, 3)
    phia = phia_term(prob)
    if prob >= 0.80:
        verdict, action = "QUARANTINE", "Hold before delivery; block linked domains; notify SOC. User never sees it."
    elif prob >= 0.40:
        verdict, action = "HUMAN REVIEW", "Deliver with warning banner and disabled links until an analyst reviews it."
    else:
        verdict, action = "DELIVER", "Deliver normally; keep for retrospective hunting."

    iocs = {k: v for k, v in extract_iocs(f"{raw}").items() if v and k in {"url", "domain", "ipv4", "email", "sha256", "md5"}}
    hdrs = {h: str(msg.get(h, "")) for h in ("From", "Reply-To", "Return-Path", "To", "Subject", "Date",
                                             "Authentication-Results") if msg.get(h)}
    return Report(subject=str(msg.get("Subject", "")), sender=from_addr, probability=prob, phia=phia,
                  verdict=verdict, action=action, signals=sig, links=links, attachments=attachments,
                  iocs=iocs, headers=hdrs)


def phia_term(p: float) -> str:
    """UK PHIA Probability Yardstick. Gaps between bands are rounded to the nearest band."""
    bands = [(0.05, "remote chance"), (0.225, "highly unlikely"), (0.375, "unlikely"),
             (0.525, "a realistic possibility"), (0.775, "likely"), (0.925, "highly likely"), (1.01, "almost certain")]
    for upper, term in bands:
        if p <= upper:
            return term
    return "almost certain"


if __name__ == "__main__":
    from pathlib import Path

    folder = Path(__file__).resolve().parents[3] / "data" / "phish_samples"
    for f in sorted(folder.glob("*.eml")):
        r = analyse_email(f.read_text())
        print(f"{f.name:40s} {r.score:3d}%  {r.verdict:12s} {r.phia}")
    # expected: 01 credential phish ~92% QUARANTINE; 02 BEC, 03 malware, 06 gift cards 60-75% HUMAN REVIEW;
    # 04 newsletter and 05 genuine IT notice below 40% DELIVER.
