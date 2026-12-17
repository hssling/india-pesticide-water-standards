"""Measured-analyte names resolved to the v1 census (study 32 extension, plan v0.2).

Water studies report isomers, metabolites and sums ("p,p'-DDE", "total HCH", "endosulfan sulphate"). The curated table
`data/lit/analyte_aliases.csv` is read first; it says which parent each measured name belongs to, whether it is the parent,
an isomer, a metabolite or a sum, and which IS 10500 Table 5 row (if any) its definition falls under. A metabolite counts
under a row only where the row's own definition includes it. Any other name goes through v1's resolver (v1 curated aliases,
then the study 24 synonym table's parent) and is a parent; a name neither knows is `unmatched`, never guessed.

Census states come from v1 `outputs/coverage.csv`, unchanged: `named_is10500`, `who_only` (WHO assessed in any form:
guideline value, health-based value, no value established, excluded), `neither`, `not_registered` (banned, refused,
withdrawn, or not in the census at all) and `not_classified` (biological products, which v1 lists but does not classify).
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd

from pws.universe import resolve

ROOT = Path(__file__).resolve().parents[3]
Kind = Literal["parent", "isomer", "sum", "metabolite", "unmatched"]
_GREEK = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "∑": "σ"}
_PRIMES = {"’": "'", "′": "'", "‘": "'", "`": "'"}


@dataclass(frozen=True)
class AnalyteMatch:
    reported: str
    parent_key: str | None
    kind: Kind
    is10500_row: str | None


def _norm(name: str) -> str:
    text = str(name).strip().casefold()
    for k, v in {**_GREEK, **_PRIMES}.items():
        text = text.replace(k, v)
    text = " ".join(text.split())
    text = text.replace(" - ", "-")
    for greek in ("alpha", "beta", "gamma", "delta"):           # "gamma hch" and "gamma-hch" are the same name
        text = text.replace(f"{greek} hch", f"{greek}-hch").replace(f"{greek} endosulfan", f"{greek}-endosulfan")
    for prefix in ("σ ", "sum of ", "total of "):
        if text.startswith(prefix):
            text = ("sum " if prefix != "σ " else "σ") + text[len(prefix):]
    return text


def _read(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel, dtype=str, keep_default_na=False)


@lru_cache(maxsize=1)
def _tables():
    aliases = _read("data/lit/analyte_aliases.csv")
    aliases["key"] = aliases["name"].map(_norm)
    if aliases["key"].duplicated().any():
        raise ValueError(f"duplicate measured-name aliases: {aliases.loc[aliases['key'].duplicated(), 'name'].tolist()}")
    rows = _read("data/group_expansion.csv")
    single = rows.groupby("active_key")["row_name"].agg(list)
    return (aliases.set_index("key"), _read("data/study24/pesticide_synonyms.csv"), _read("data/aliases.csv"),
            single, _read("outputs/coverage.csv").set_index("active_key"))


def resolve_analyte(name: str) -> AnalyteMatch:
    aliases, synonyms, v1_aliases, rows, _ = _tables()
    key = _norm(name)
    if key in aliases.index:
        a = aliases.loc[key]
        return AnalyteMatch(name, a["parent_key"], a["kind"], a["is10500_row"] or None)
    parent = resolve(name, synonyms, v1_aliases)
    if parent is None:
        return AnalyteMatch(name, None, "unmatched", None)
    parent_rows = rows.get(parent, [])
    row = parent_rows[0] if len(parent_rows) == 1 else None   # a parent spread over several rows (HCH) has no single row
    return AnalyteMatch(name, parent, "parent", row)


def _coverage_row(parent_key: str | None):
    if parent_key is None:
        raise ValueError("an unmatched analyte has no census state")
    cov = _tables()[4]
    return cov.loc[parent_key] if parent_key in cov.index else None


def census_state(parent_key: str | None) -> str:
    row = _coverage_row(parent_key)
    if row is None or row["on_registered"] != "True":
        return "not_registered"
    if row["is10500"] == "not_classified":
        return "not_classified"
    if row["is10500"] == "named_limit":
        return "named_is10500"
    return "neither" if row["who"] == "not_covered" else "who_only"


def v1_status(parent_key: str) -> str:
    row = _coverage_row(parent_key)
    return "not_in_census" if row is None else row["status"]
