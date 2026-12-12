# Intel Cycle Desk — side challenges (Team Chaos, SpyHack 2026)

One tool for both side challenges:
- **Intelligence Evolved**: aids every stage of the intelligence cycle (direction, collection, processing, analysis, dissemination, feedback).
- **No Time to Lie**: the "Real or fake?" tab decides whether a source or pasted post can be believed, and shows why.

Run (from the repo root):

```bash
python -m streamlit run side_challenges/app.py --server.enableCORS false --server.enableXsrfProtection false
```

This is a standalone app: it shows only this tool, not the main-challenge pages.
AI: set `GEMINI_API_KEY` in `.env` (offline fallback if missing). All data is SYNTHETIC.
Engine: `src/spyhack/tools/intel_cycle.py`; AI layer: `src/spyhack/llm.py`; scenario: `data/intel_scenario/gantry_SYNTHETIC.json`.
