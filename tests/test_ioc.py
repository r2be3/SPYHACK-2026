# tests/test_ioc.py — run with:  python -m pytest -q
from pathlib import Path

from src.spyhack.tools.ioc import defang, extract_iocs, refang, to_rows, to_stix_bundle

SAMPLE = (Path(__file__).resolve().parents[1] / "data" / "sample_threat_report_SYNTHETIC.txt").read_text()


def test_refang_and_defang_roundtrip():
    assert refang("hxxps[:]//evil[.]example/a") == "https://evil.example/a"
    assert refang("admin[at]x[.]example") == "admin@x.example"
    assert defang("http://evil.example") == "hxxp[://]evil[.]example"
    assert refang(defang("http://evil.example/x")) == "http://evil.example/x"


def test_sample_report():
    i = extract_iocs(SAMPLE)
    assert i["ipv4"] == ["203.0.113.45", "198.51.100.23"]
    assert "2001:db8::dead:beef" in i["ipv6"]
    assert "https://cdn-update.example/payload/stage2.bin" in i["url"]
    assert {"hr-portal.example", "cdn-update.example", "files.grey-heron.example"} <= set(i["domain"])
    assert "invoice_2026.xlsm" not in i["domain"] and "stage2.bin" not in " ".join(i["domain"])
    assert set(i["email"]) == {"recruitment@hr-portal.example", "admin@grey-heron.example"}
    assert i["md5"] == ["2eb118bd5e708d243c195de83811a781"]
    assert len(i["sha1"]) == 1 and len(i["sha256"]) == 2
    assert i["cve"] == ["CVE-2099-12345"]
    assert i["attack"] == ["T1566.001", "T1059.001"]


def test_no_false_positives():
    i = extract_iocs("version 10.2.3.4567 at 10:22:33, ip 999.1.1.1, file report.pdf")
    assert i["ipv4"] == [] and i["ipv6"] == [] and i["domain"] == []


def test_rows_and_stix():
    i = extract_iocs("beacon to 203.0.113.9 and CVE-2099-0001")
    rows = to_rows(i)
    assert {"type": "ipv4", "value": "203.0.113.9", "defanged": "203[.]0[.]113[.]9"} in rows
    b = to_stix_bundle(i)
    types = sorted(o["type"] for o in b["objects"])
    assert types == ["indicator", "vulnerability"]
    ind = next(o for o in b["objects"] if o["type"] == "indicator")
    assert ind["pattern"] == "[ipv4-addr:value = '203.0.113.9']"
