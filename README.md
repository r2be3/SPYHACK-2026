# SpyHack 2026 — Team Chaos

**Summary:** Phishing triage that makes the computer, not the user, judge every email, and explain why. Our answer to [NCSC research problem book CC4: "How do we make phishing a thing of the past?"](https://www.ncsc.gov.uk/collection/problem-book/cross-cutting/cc4-make-phishing-thing-past).

## Problem
Phishing is still the most common way into an organisation, and security advice still asks users to spot it.
The NCSC's problem book (CC4) says: *"we shouldn't expect a user to be able to detect a suspicious message when a computer can't."*
SOC and IT teams need a triage step that stops obvious phish, routes the grey cases to an analyst, and explains every decision.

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
- **Phishing Triage** (`pages/3_Phishing_Triage.py`, engine `src/spyhack/tools/phish.py`): our NCSC CC4 entry, see Demo steps.
- **Intel Cycle Desk** (separate app `side_challenges/app.py`, run `cd side_challenges && python -m streamlit run app.py`; engine `src/spyhack/tools/intel_cycle.py`, Claude layer `src/spyhack/llm.py`): side challenges *Intelligence Evolved* and *No Time to Lie*. One synthetic case walked through all six stages of the intelligence cycle, plus a **Real or fake?** tab that verifies any source or pasted post. See the second Demo steps section.
- Code lives in `src/spyhack/tools/` (standard library only) so it can be reused in any new page or script.

Run all tests (expected: all passed):

```bash
python -m pytest -q
```

## Demo steps (page: **Phishing Triage** in the sidebar)
1. **Single email** tab → load `01_credential_phish_SYNTHETIC.eml` → red QUARANTINE, 92% (*highly likely* on the PHIA yardstick), with every reason shown: lookalike domain `northbrldge-uni`, link text that hides a raw IP, DMARC fail.
2. Load `05_genuine_it_notice_SYNTHETIC.eml` → it mentions passwords but is DELIVERED (*unlikely*): the tool is not a keyword filter. Download the BLUF intelligence brief and the STIX 2.1 IOC bundle.
3. **Mailbox triage** tab → all six emails ranked at once: the user is never asked to judge any of the suspicious ones. The BEC payment-change email passes SPF/DKIM/DMARC yet still goes to an analyst because of content and Reply-To signals.

## Demo steps (Intel Cycle Desk, side challenges *Intelligence Evolved* + *No Time to Lie*)
Run it with `cd side_challenges && python -m streamlit run app.py`. Full walkthrough of all 8 chapters: [side_challenges/README.md](side_challenges/README.md).
1. **Direction**: the requirement "Who caused the crane outage, and will it repeat in 72 hours?" becomes five PIRs (Claude, or a cached set offline). Each PIR is tied to the claims that answer it, so open gaps show in red.
2. **Collection + Processing**: eight synthetic sources get Admiralty grades automatically. Three social media posts repeating a rumour are detected as near-identical copies, counted as one voice, and graded E5/F5 because the A-graded controller log contradicts them (bridge to *No Time to Lie*). An encoded note is decoded by the cipher solver; IOCs, pivots and a timeline are extracted.
3. **Analysis to Feedback**: the ACH matrix, weighted by source grade, puts H1 (cyber intrusion via vendor access) at *likely* (63%). Click **Ingest late report S9**: the vendor confirms the login came from the phishing IP, the PIR2 gap closes, and H1 moves to *highly likely* (89%) with a change log. Analyst overrides need a reason and go into the audit log. The BLUF report is generated from the engine; the AI only polishes wording.
4. **III · Rumour check** (No Time to Lie): pick S3, the Telegram rumour. Verdict: LIKELY FALSE OR MISLEADING, with every signal shown (F5 grade, contradicted by the A1 log and B2 police statement, copy-paste amplification, new accounts, urgency and cover-up language) and a public correction built only from better-graded sources. Paste any new post to check it live; it also joins the case and the assessment re-runs.

AI: set `GEMINI_API_KEY` in `.env` (Gemini is used first; `ANTHROPIC_API_KEY` also works). With no key the page runs fully offline on rules and cached results.

## Data sources
- `data/sample_events_SYNTHETIC.csv` — synthetic placeholder data, not real.
- `data/phish_samples/*.eml` — six synthetic emails (fictional organisation `northbridge-uni.example`, RFC 5737 IPs, placeholder bank details). Not real messages.
- `data/intel_scenario/gantry_SYNTHETIC.json` — synthetic Operation GANTRY case (fictional Port of Northmere, KraneTech, BLACK TIDE; RFC 5737 IPs). Includes cached PIRs so the demo works offline.
- `data/intel_scenario/lantern_SYNTHETIC.json` — synthetic Operation LANTERN case (fictional city of Kestrelford, fake evacuation alert and deepfake; RFC 5737 IPs).
- `data/sample_threat_report_SYNTHETIC.txt` — synthetic threat report; IPs/domains are reserved documentation ranges (RFC 5737, RFC 3849, `.example`), CVE-2099-12345 is a placeholder.
- _[Organiser-provided data, with Admiralty grading where useful]_

## AI-use disclosure
- **In the products**: Google Gemini (optional, via `GEMINI_API_KEY`) drafts PIRs, analyses pasted sources and polishes report wording in the Intel Cycle Desk. It never sets probabilities, grades or verdicts. Everything runs offline without it.
- **Building them**: we used Claude (Anthropic) as a coding assistant for code, tests and design; the team reviewed and ran everything.

## Limitations
- Phishing triage is heuristic (about 20 weighted signals combined by noisy-OR); weights are expert judgement, not trained on a labelled corpus. Next step: calibrate on a public phishing dataset.
- It trusts the receiving server's `Authentication-Results` header and does not detonate links or attachments.
- A compromised genuine account passes all sender checks; only content signals catch it.
- Intel Cycle Desk: ACH probabilities come from a simple weighted softmax over consistency ratings; they are an aid to judgement, not a calibrated forecast. Admiralty grades are suggestions from origin type and cross-source corroboration, and the analyst can override them (logged).
- Misuse risk: reading mail content is sensitive. Run it inside the mail gateway, log every decision, keep a human in the loop for the review band, and store only indicators, not message bodies.

## Project layout
```
app.py              Streamlit app (entry point)
pages/              Extra app pages (IOC Extractor, Cipher Solver, Phishing Triage)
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
