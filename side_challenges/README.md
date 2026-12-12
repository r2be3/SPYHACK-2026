# Intel Cycle Desk — side challenges (Team Chaos, SpyHack 2026)

One tool for both side challenges:
- **Intelligence Evolved**: aids every stage of the intelligence cycle (direction, collection, processing, analysis, dissemination, feedback).
- **Deception test** (our extra): throws sources out as if they were planted and finds the *deception cost*, the smallest number of fake sources that would flip our conclusion (a Curveball check).
- **No Time to Lie**: the "Real or fake?" tab decides whether a source or pasted post can be believed, and shows why.

Run (from the repo root):

```bash
cd side_challenges && python -m streamlit run app.py
```

Start it from the `side_challenges` folder so it picks up its dark theme (`side_challenges/.streamlit/config.toml`). This is a standalone app: it shows only this tool, not the main-challenge pages.
AI: set `GEMINI_API_KEY` in `.env` (offline fallback if missing). All data is SYNTHETIC.
Engine: `src/spyhack/tools/intel_cycle.py`; AI layer: `src/spyhack/llm.py`; scenarios: `data/intel_scenario/*_SYNTHETIC.json` (GANTRY = port crane outage, LANTERN = fake evacuation alert + deepfake; switch in the sidebar).
