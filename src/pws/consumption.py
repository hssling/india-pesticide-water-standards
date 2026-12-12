"""Consumption by coverage state (study 32; the rules of study 30 applied per state).

Rows of the plant protection directorate's table are split on "+"; each part is resolved to a family (curated DPPQS spelling variants first,
then the synonym table and aliases). Lower bound: rows naming only one active of the state; upper bound: every row naming one, mixtures at full
weight, so a row naming actives of different states counts in each. Bands beside the shares: `unmatched_t` (a part that cannot be identified) and
`unregistered_t` (identified parts whose family is not on the registered list). Bio rows are excluded; a blank or text cell is not zero.
"""
from pathlib import Path

import pandas as pd

from pws.universe import family_of, parent_key, resolve

DATA = Path(__file__).resolve().parents[2] / "data"
HEADLINE_YEARS = ["2021-22", "2022-23", "2023-24", "2024-25"]


def load_overrides():
    return pd.read_csv(DATA / "dppqs_name_overrides.csv")


def _parts(name):
    return [p.strip() for p in str(name).split("+") if p.strip()]


def _family(part, synonyms, overrides, aliases=None, via=None):
    n = " ".join(part.casefold().split())
    hit = overrides[overrides["name_raw"].astype(str).map(lambda x: " ".join(x.casefold().split())) == n]
    if len(hit):
        return family_of(str(hit.iloc[0]["active_key"]).lower(), synonyms, via)
    found = resolve(part, synonyms, pd.DataFrame(columns=["name", "active_key", "reason"]) if aliases is None else aliases)
    return None if found is None else family_of(found, synonyms, via)


def share_by_state(table, states, registered_families, synonyms, overrides=None, aliases=None, via=None):
    """One row per state and year; `states` maps a label to a set of family keys."""
    overrides = load_overrides() if overrides is None else overrides
    chem = table[(table["section"] == "chemical") & table["reported"]]
    fam = {n: [_family(p, synonyms, overrides, aliases, via) for p in _parts(n)] for n in chem["name"].unique()}
    out = []
    for year, rows in chem.groupby("year"):
        total = float(rows["value"].sum())
        unmatched = sum(v for n, v in zip(rows["name"], rows["value"]) if any(f is None for f in fam[n]))
        unreg = sum(v for n, v in zip(rows["name"], rows["value"]) if any(f is not None and f not in registered_families for f in fam[n]))
        not_rep = int((~table[(table["section"] == "chemical") & (table["year"] == year)]["reported"]).sum())
        prov = bool(table[table["year"] == year]["provisional"].any())
        for label, keys in states.items():
            lower = upper = 0.0
            for n, v in zip(rows["name"], rows["value"]):
                hit = [f for f in fam[n] if f in keys]
                if hit:
                    upper += v
                    if len(fam[n]) == 1:
                        lower += v
            out.append({"state": label, "year": year, "lower_t": lower, "upper_t": upper, "total_chemical_t": total,
                        "lower_pct": 100 * lower / total if total else float("nan"),
                        "upper_pct": 100 * upper / total if total else float("nan"),
                        "unmatched_t": float(unmatched), "unregistered_t": float(unreg), "rows_not_reported": not_rep,
                        "provisional": prov})
    return pd.DataFrame(out)


def headline(df):
    """The 2021-22 to 2024-25 rows; 2025-26 (provisional) is shown apart."""
    return df[df["year"].isin(HEADLINE_YEARS) & ~df["provisional"]].reset_index(drop=True)
