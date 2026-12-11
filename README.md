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

## Demo steps
1. _[Step the judge sees first]_
2. _[Step 2]_
3. _[Step 3: the payoff]_

## Data sources
- `data/sample_events_SYNTHETIC.csv` — synthetic placeholder data, not real.
- _[Organiser-provided data, with Admiralty grading where useful]_

## AI-use disclosure
_[Which AI tools we used (e.g. Claude for code help / entity extraction) and for what.]_

## Limitations
- _[Accuracy limits, data gaps, what would change our assessment]_
- _[Misuse risks and mitigations: access control, audit logging, human-in-the-loop]_

## Project layout
```
app.py              Streamlit app (entry point)
src/spyhack/        Shared code (config, data loading)
data/               Offline fallback data (CSV/JSON)
scripts/            Smoke test and helpers
```

## Team — Team Chaos
_[Names + roles]_

## Licence
MIT
