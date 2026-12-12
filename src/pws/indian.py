"""Indian standards as transcribed tables: IS 10500:2012 Table 5, IS 14543:2024 Annex D, and the packaged-water limits (study 32).

The tables are transcribed by hand from the archived documents; tests re-read every row from the PDFs when they are present.
The BIS PDFs are never committed (their footers carry the downloader's account details).
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data"


def is10500():
    """The 18 rows of Table 5 with `active_keys` from data/group_expansion.csv (a row can name several actives)."""
    t = pd.read_csv(DATA / "is10500_table5.csv", keep_default_na=False, dtype=str)
    ex = pd.read_csv(DATA / "group_expansion.csv")
    t["active_keys"] = [list(ex.loc[ex["row_name"] == p, "active_key"]) for p in t["pesticide"]]
    return t


def annex_d():
    """The 16 entries of IS 14543:2024 Annex D (names of the pesticides to which clause 5.4 applies)."""
    t = pd.read_csv(DATA / "is14543_annexd.csv", keep_default_na=False, dtype=str)
    ex = pd.read_csv(DATA / "annexd_expansion.csv", dtype=str)
    t["active_keys"] = [ex.loc[ex["row_name"] == p, "active_keys"].iloc[0].split(";") for p in t["pesticide"]]
    return t


def packaged_limits():
    return pd.read_csv(DATA / "packaged_water_limits.csv", keep_default_na=False, dtype=str)


def fssai_generic():
    """FSSAI chapter 2.10.8 as worded: every pesticide individually 0.1 ug/L, total 0.5 ug/L."""
    r = packaged_limits().set_index("instrument").loc["FSSAI 2.10.8"]
    return {"individual_ug_l": float(r["individual_ug_l"]), "total_ug_l": float(r["total_ug_l"]), "wording": r["wording"]}
