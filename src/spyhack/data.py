# src/spyhack/data.py
"""Load offline fallback data so the demo never depends on wifi."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import DATA_DIR


def list_data_files() -> list[Path]:
    return sorted(p for p in DATA_DIR.glob("*") if p.suffix in {".csv", ".json"})


def load_table(path: Path) -> pd.DataFrame:
    if path.suffix == ".csv":
        return pd.read_csv(path)
    return pd.read_json(path)
