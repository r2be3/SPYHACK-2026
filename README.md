# SpyHack 2026 — Team Chaos

**Summary:** _[One line: what our tool does and who it is for. Fill in on the day.]_

## Problem
_[Who in intelligence/security has this pain, and why it matters.]_

## Setup — no install (browser only, any computer)
1. On the repo page on GitHub, click the green **Code** button → **Codespaces** tab → **Create codespace on main**.
2. Wait 2–3 minutes. Dependencies install and the app starts by itself.
3. The app opens in a preview tab (or open the **Ports** tab → port 8501 → globe icon).

Stop the codespace when done (GitHub → Codespaces → ⋯ → Stop) to save free hours.

## Setup — local (one command)
Python 3.11+ needed.

```bash
pip install -r requirements.txt && streamlit run app.py
```

Optional: copy `.env.example` to `.env` and add your API key. Never commit `.env`.

Quick self-test (no browser needed):

```bash
python scripts/smoke_test.py
# expected: OK: app rendered. Title: 🕵️ Team Chaos — SpyHack 2026
```

## Ready-made tools (open from the app's left sidebar)
- **IOC Extractor** (`pages/1_IOC_Extractor.py`): paste text → IPs, domains, URLs, emails, MD5/SHA1/SHA256, CVEs, MITRE ATT&CK IDs. Refangs `hxxp`/`[.]`/`[at]` input, shows defanged output, exports CSV / JSON / STIX 2.1.
- **Cipher Solver** (`pages/2_Cipher_Solver.py`): auto-solve (up to 4 layers) across Base64/32/85, hex, binary, decimal, Morse, URL, Caesar/ROT13, Atbash, Vigenère (key cracking), single-byte XOR; plus manual tools.
- Code lives in `src/spyhack/tools/` (standard library only) so it can be reused in any new page or script.

Run all tests (expected: all passed):

```bash
python -m pytest -q
```

## Demo steps
1. _[Step the judge sees first]_
2. _[Step 2]_
3. _[Step 3: the payoff]_

## Data sources
- `data/sample_events_SYNTHETIC.csv` — synthetic placeholder data, not real.
- `data/sample_threat_report_SYNTHETIC.txt` — synthetic threat report; IPs/domains are reserved documentation ranges (RFC 5737, RFC 3849, `.example`), CVE-2099-12345 is a placeholder.
- _[Organiser-provided data, with Admiralty grading where useful]_

## AI-use disclosure
_[Which AI tools we used (e.g. Claude for code help / entity extraction) and for what.]_

## Limitations
- _[Accuracy limits, data gaps, what would change our assessment]_
- _[Misuse risks and mitigations: access control, audit logging, human-in-the-loop]_

## Project layout
```
app.py              Streamlit app (entry point)
pages/              Extra app pages (IOC Extractor, Cipher Solver)
src/spyhack/        Shared code (config, data loading)
src/spyhack/tools/  IOC extractor + cipher solver (stdlib only)
tests/              pytest tests
data/               Offline fallback data (CSV/JSON)
scripts/            Smoke test and helpers
```

## Team — Team Chaos
_[Names + roles]_

## Licence
MIT
