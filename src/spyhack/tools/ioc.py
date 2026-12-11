# src/spyhack/tools/ioc.py
"""IOC extractor: pull indicators out of free text, with defang/refang.

Standard library only. Usage:
    from src.spyhack.tools.ioc import extract_iocs
    iocs = extract_iocs(text)          # {"ipv4": [...], "domain": [...], ...}

Self-test:  python -m src.spyhack.tools.ioc
"""
from __future__ import annotations

import ipaddress
import json
import re
import uuid
from datetime import datetime, timezone

IOC_TYPES = ["url", "domain", "ipv4", "ipv6", "email", "md5", "sha1", "sha256", "cve", "attack"]

# ---------------------------------------------------------------- refang / defang
_REFANG_RULES = [
    (re.compile(r"\bhxxp(s?)", re.I), r"http\1"),
    (re.compile(r"\bh\[tt\]p(s?)", re.I), r"http\1"),
    (re.compile(r"\bfxp\b", re.I), "ftp"),
    (re.compile(r"\[://\]|\(://\)"), "://"),
    (re.compile(r"\[:\]|\(:\)"), ":"),
    (re.compile(r"\[\s*/\s*\]"), "/"),
    (re.compile(r"\s*(?:\[dot\]|\(dot\)|\{dot\})\s*", re.I), "."),
    (re.compile(r"\[\.\]|\(\.\)|\{\.\}"), "."),
    (re.compile(r"\s*(?:\[at\]|\(at\)|\{at\})\s*", re.I), "@"),
    (re.compile(r"\[@\]|\(@\)|\{@\}"), "@"),
]


def refang(text: str) -> str:
    """Turn defanged indicators back into real ones: hxxp[:]//evil[.]com -> http://evil.com"""
    for pattern, repl in _REFANG_RULES:
        text = pattern.sub(repl, text)
    return text


def defang(value: str) -> str:
    """Make an indicator safe to share (not clickable): http://evil.com -> hxxp[://]evil[.]com"""
    value = re.sub(r"^http", "hxxp", value, flags=re.I)
    value = re.sub(r"^ftp", "fxp", value, flags=re.I)
    value = value.replace("://", "[://]").replace("@", "[@]")
    if ":" in value and "[://]" not in value and _is_ipv6(value):
        return value.replace(":", "[:]")
    return value.replace(".", "[.]")


# ---------------------------------------------------------------- patterns
# File extensions that look like TLDs but are almost always file names.
_FILE_EXT = {
    "exe", "dll", "sys", "bat", "ps1", "vbs", "js", "py", "sh", "txt", "log", "doc", "docx",
    "xls", "xlsx", "xlsm", "ppt", "pptx", "pdf", "zip", "rar", "7z", "gz", "tar", "png", "jpg",
    "jpeg", "gif", "bmp", "csv", "json", "xml", "html", "htm", "php", "asp", "aspx", "jar",
    "lnk", "iso", "img", "msi", "tmp", "dat", "bin", "cfg", "ini", "yml", "yaml", "md",
}

RE_URL = re.compile(r"\b(?:https?|ftp)://[^\s<>\"'`)\]]+", re.I)
RE_EMAIL = re.compile(r"\b[a-z0-9._%+-]+@(?:[a-z0-9-]+\.)+[a-z]{2,24}\b", re.I)
RE_DOMAIN = re.compile(r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}\b", re.I)
RE_IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)")
RE_IPV6 = re.compile(r"(?<![:\w])(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![:\w])", re.I)
RE_MD5 = re.compile(r"\b[a-f0-9]{32}\b", re.I)
RE_SHA1 = re.compile(r"\b[a-f0-9]{40}\b", re.I)
RE_SHA256 = re.compile(r"\b[a-f0-9]{64}\b", re.I)
RE_CVE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.I)
RE_ATTACK = re.compile(r"\b(?:T\d{4}(?:\.\d{3})?|TA\d{4})\b")  # MITRE ATT&CK technique/tactic IDs


def _is_ipv6(s: str) -> bool:
    try:
        return isinstance(ipaddress.ip_address(s), ipaddress.IPv6Address)
    except ValueError:
        return False


def _uniq(items) -> list[str]:
    seen, out = set(), []
    for it in items:
        key = it.lower()
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def extract_iocs(text: str, do_refang: bool = True) -> dict[str, list[str]]:
    """Return {type: [unique values in order of appearance]} for every IOC type."""
    if do_refang:
        text = refang(text)

    urls = [u.rstrip(".,;:!?") for u in RE_URL.findall(text)]
    emails = RE_EMAIL.findall(text)

    ipv4 = []
    for ip in RE_IPV4.findall(text):
        try:
            ipaddress.IPv4Address(ip)
            ipv4.append(ip)
        except ValueError:
            pass

    ipv6 = [m for m in RE_IPV6.findall(text) if m.count(":") >= 2 and _is_ipv6(m)]
    ipv6 = [m for m in ipv6 if not re.fullmatch(r"[\d:]+", m) or "::" in m]  # skip times like 10:22:33

    domains = []
    for d in RE_DOMAIN.findall(text):
        tld = d.rsplit(".", 1)[-1].lower()
        if tld in _FILE_EXT or d.replace(".", "").isdigit():
            continue
        domains.append(d.lower())

    sha256 = RE_SHA256.findall(text)
    sha1 = RE_SHA1.findall(text)
    md5 = RE_MD5.findall(text)

    return {
        "url": _uniq(urls),
        "domain": _uniq(domains),
        "ipv4": _uniq(ipv4),
        "ipv6": _uniq(ipv6),
        "email": _uniq(e.lower() for e in emails),
        "md5": _uniq(h.lower() for h in md5),
        "sha1": _uniq(h.lower() for h in sha1),
        "sha256": _uniq(h.lower() for h in sha256),
        "cve": _uniq(c.upper() for c in RE_CVE.findall(text)),
        "attack": _uniq(RE_ATTACK.findall(text)),
    }


def to_rows(iocs: dict[str, list[str]]) -> list[dict]:
    """Flatten to table rows: type, value, defanged."""
    rows = []
    for t in IOC_TYPES:
        for v in iocs.get(t, []):
            safe = defang(v) if t in {"url", "domain", "ipv4", "ipv6", "email"} else v
            rows.append({"type": t, "value": v, "defanged": safe})
    return rows


# ---------------------------------------------------------------- STIX 2.1 export
_STIX_PATTERN = {
    "url": "[url:value = '{v}']",
    "domain": "[domain-name:value = '{v}']",
    "ipv4": "[ipv4-addr:value = '{v}']",
    "ipv6": "[ipv6-addr:value = '{v}']",
    "email": "[email-addr:value = '{v}']",
    "md5": "[file:hashes.MD5 = '{v}']",
    "sha1": "[file:hashes.'SHA-1' = '{v}']",
    "sha256": "[file:hashes.'SHA-256' = '{v}']",
}


def to_stix_bundle(iocs: dict[str, list[str]], label: str = "SpyHack extraction") -> dict:
    """Minimal STIX 2.1 bundle of Indicator objects (CVE -> vulnerability objects)."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    objects = []
    for t, values in iocs.items():
        for v in values:
            if t in _STIX_PATTERN:
                objects.append({
                    "type": "indicator", "spec_version": "2.1",
                    "id": f"indicator--{uuid.uuid4()}", "created": now, "modified": now,
                    "name": f"{t}: {v}", "description": label,
                    "pattern": _STIX_PATTERN[t].format(v=v.replace("'", "\\'")),
                    "pattern_type": "stix", "valid_from": now,
                })
            elif t == "cve":
                objects.append({
                    "type": "vulnerability", "spec_version": "2.1",
                    "id": f"vulnerability--{uuid.uuid4()}", "created": now, "modified": now,
                    "name": v,
                    "external_references": [{"source_name": "cve", "external_id": v}],
                })
    return {"type": "bundle", "id": f"bundle--{uuid.uuid4()}", "objects": objects}


if __name__ == "__main__":
    sample = "C2 at hxxps[:]//update-check[.]example/beacon from 203.0.113[.]7, CVE-2099-12345, T1059.001"
    found = extract_iocs(sample)
    print(json.dumps({k: v for k, v in found.items() if v}, indent=2))
    # expected: url, domain update-check.example, ipv4 203.0.113.7, cve, attack
