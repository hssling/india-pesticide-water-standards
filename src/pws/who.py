"""WHO Guidelines for drinking-water quality (4th edition with addenda 1 to 3): pesticide entries (study 32).

Tables 8.14 and 8.19 (guideline values), 8.12 (excluded), 8.13 and 8.18 (no value established) are transcribed in
data/who_pesticides.csv; numeric health-based values for Table 8.13 chemicals (chapter 12 fact sheets) are in data/who_health_based.csv and
become a separate state, `health_based_value_only`. Precedence of states: guideline value, health-based value only, no value established, excluded.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data"
ORDER = ["guideline_value", "health_based_value_only", "no_value_established", "excluded"]


def entries():
    """One row per WHO entry and state: entry, table, state, value_ug_l, printed_value, reason, page, remarks,
    metabolite_or_group, biological. Table 8.13 chemicals with a numeric health-based value get an extra row."""
    t = pd.read_csv(DATA / "who_pesticides.csv", keep_default_na=False, dtype={"printed_value": str, "table": str})
    t["metabolite_or_group"] = t["metabolite_or_group"].astype(int).astype(bool)
    t["biological"] = t["biological"].astype(int).astype(bool)
    t["value_ug_l"] = pd.to_numeric(t["value_ug_l"], errors="coerce")
    hb = pd.read_csv(DATA / "who_health_based.csv")
    extra = []
    for r in hb.to_dict("records"):
        base = t[(t["entry"] == r["entry"]) & (t["table"] == "8.13")].iloc[0].to_dict()
        base.update({"state": "health_based_value_only", "value_ug_l": r["hbv_ug_l"], "printed_value": "",
                     "reason": "health-based value in the chapter 12 fact sheet", "page": r["page_full_document"]})
        extra.append(base)
    return pd.concat([t, pd.DataFrame(extra)], ignore_index=True)


def strongest(states):
    """The strongest WHO state among an active's entries; `not_covered` when it has none."""
    present = set(states)
    for s in ORDER:
        if s in present:
            return s
    return "not_covered"
