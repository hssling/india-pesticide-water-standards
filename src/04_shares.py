"""Consumption shares by coverage state (registered non-biological families) and the band name lists."""
from pathlib import Path

import pandas as pd

from pws.consumption import _family, _parts, load_overrides, share_by_state
from pws.dppqs import read_table
from pws.tables import registered_view
from pws.universe import registered_families

ROOT = Path(__file__).resolve().parents[1]
D, OUT, RAW = ROOT / "data", ROOT / "outputs", ROOT / "data_raw"


def main():
    syn = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
    uni = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
    av, al = pd.read_csv(D / "assess_via.csv"), pd.read_csv(D / "aliases.csv")
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    reg = registered_view(cov)
    fam = lambda mask: set(reg.loc[mask, "family"])  # noqa: E731
    named = reg["is10500"] == "named_limit"
    assessed = reg["who"] != "not_covered"
    states = {"is10500_named": fam(named), "who_guideline_value": fam(reg["who"] == "guideline_value"),
              "who_assessed_any": fam(assessed), "gap_neither": fam(~named & ~assessed), "either_named_or_assessed": fam(named | assessed)}
    table = read_table(RAW / "dppqs_pesticidewise_consumption_2021-26.xlsx")
    ovr = load_overrides()
    regfam = registered_families(uni, syn, av)
    out = share_by_state(table, states, regfam, syn, ovr, al, av)
    out.to_csv(OUT / "consumption_share.csv", index=False)
    chem = table[(table["section"] == "chemical") & table["reported"]]
    unm, unr, gap = [], [], []
    for name, g in chem.groupby("name"):
        fs = [_family(p, syn, ovr, al, av) for p in _parts(name)]
        years = {y: float(v) for y, v in g.groupby("year")["value"].sum().items()}
        if any(f is None for f in fs):
            unm.append({"name": name, **years})
        if any(f is not None and f not in regfam for f in fs):
            unr.append({"name": name, "families": "; ".join(str(f) for f in fs), **years})
        if any(f in states["gap_neither"] for f in fs):
            gap.append({"name": name, "gap_families": "; ".join(sorted({f for f in fs if f in states["gap_neither"]})),
                        "single_active_row": len(fs) == 1, **years})
    pd.DataFrame(unm).to_csv(OUT / "consumption_unmatched_names.csv", index=False)
    pd.DataFrame(unr).to_csv(OUT / "consumption_unregistered_names.csv", index=False)
    pd.DataFrame(gap).to_csv(OUT / "consumption_rows_gap.csv", index=False)
    y = out[out["year"].isin(["2021-22", "2024-25", "2025-26"])]
    print(y[["state", "year", "lower_pct", "upper_pct", "unmatched_t", "unregistered_t", "total_chemical_t"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
