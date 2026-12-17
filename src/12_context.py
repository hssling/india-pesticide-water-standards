"""Plan v0.2: build the population-context tables from the archived raw files.

Run: PYTHONPATH=src C:/Python314/python.exe src/12_context.py
Reads data_raw/context/nfhs5_dhs_api_water.json and data_raw/context/dppqs_statewise_consumption_chemical.xlsx (git-ignored;
hashed in data/source_register.csv); writes data/context/nfhs5_state_water.csv and data/context/dppqs_state_consumption.csv.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.context import DPPQS_CSV, NFHS5_CSV, build_dppqs_state, build_nfhs5_water  # noqa: E402

if __name__ == "__main__":
    raw = ROOT / "data_raw" / "context"
    NFHS5_CSV.parent.mkdir(parents=True, exist_ok=True)
    nfhs = build_nfhs5_water(json.loads((raw / "nfhs5_dhs_api_water.json").read_text(encoding="utf-8")))
    nfhs.to_csv(NFHS5_CSV, index=False)
    build_dppqs_state(raw / "dppqs_statewise_consumption_chemical.xlsx").to_csv(DPPQS_CSV, index=False)
    print(f"wrote {NFHS5_CSV.name} ({len(nfhs)} units) and {DPPQS_CSV.name}")
