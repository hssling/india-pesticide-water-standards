"""Measured-analyte names resolved to the v1 census (study 32 extension, plan v0.2).

Water studies report isomers, metabolites and sums ("p,p'-DDE", "total HCH", "endosulfan sulphate"). A name is normalised
(case, Greek letters, primes and accents, BHC = HCH, 4,4'/2,4' = p,p'/o,p', "(total)" and "x total" = "total x", sums joined
with "+", "&" or "and" put in a fixed order) and then looked up, in this order:
1. the curated table `data/lit/analyte_aliases.csv` (parent, kind, IS 10500 row, reason);
2. v1's resolver (v1 curated aliases, then the study 24 synonym table's parent);
3. a census key itself (an `active_key` or a `family` of v1 `outputs/coverage.csv`).
A name none of these knows is `unmatched`, never guessed. Kinds: parent, isomer, metabolite, sum, class_total (a total over a
class, such as "Total OCPs", which matches no single active) and unmatched. A metabolite counts under an IS 10500 row only
where the row's own definition includes it.

Census states are family-level (an active and its salts, esters and folded isomers share one family in v1):
`named_is10500`, `who_only` (WHO assessed in any form), `neither`, `not_registered` (no member on the registered list),
`not_classified` (biologicals) and `not_in_census` (a key v1 never listed). `v1_status` gives the family's most current
status (registered before restricted, before banned).
"""
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd

from pws.universe import resolve

ROOT = Path(__file__).resolve().parents[3]
Kind = Literal["parent", "isomer", "sum", "metabolite", "class_total", "unmatched"]
_CHARS = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "∑": "σ", "’": "'", "′": "'", "‘": "'", "`": "'",
          "´": "'", "ʹ": "'", "−": "-", "–": "-", "—": "-"}
_STATUS_ORDER = ("registered", "restricted_registered", "banned_formulation_only", "withdrawn", "refused", "banned")


@dataclass(frozen=True)
class AnalyteMatch:
    reported: str
    parent_key: str | None
    kind: Kind
    is10500_row: str | None


def _norm(name) -> str:
    text = str(name).strip().casefold()
    for k, v in _CHARS.items():
        text = text.replace(k, v)
    text = re.sub(r"\bbhc\b", "hch", text)
    text = re.sub(r"\b4,4'-", "p,p'-", text)
    text = re.sub(r"\b2,4'-", "o,p'-", text)
    text = re.sub(r"\b(p|o)p'-", lambda m: f"{m[1]},p'-", text)
    text = re.sub(r"\b(p|o),p-", lambda m: f"{m[1]},p'-", text)
    text = re.sub(r"\b(p|o)p-(?=dd[dte]\b)", lambda m: f"{m[1]},p'-", text)        # pp-DDT, op-DDE
    text = re.sub(r"\b4,4-(?=dd[dte]\b)", "p,p'-", text)                             # 4,4-DDE
    text = re.sub(r"\b2,4-(?=dd[dte]\b)", "o,p'-", text)                             # 2,4-DDE (never 2,4-D)
    text = text.replace("endosulphan", "endosulfan")
    text = " ".join(text.split())
    text = re.sub(r"\s*-\s*", "-", text)
    text = re.sub(r"^σ[\s-]*", "σ", text)
    for greek in ("alpha", "beta", "gamma", "delta"):
        text = re.sub(rf"\b{greek} (hch|endosulfan)\b", rf"{greek}-\1", text)
    m = re.fullmatch(r"(.+?)\s*\(total\)", text) or re.fullmatch(r"(.+?) total", text)
    if m:
        text = f"total {m[1]}"
    text = re.sub(r"^(total|sum)-", r"\1 ", text)
    text = re.sub(r"^sum of ", "sum ", text)
    if "(" not in text and re.search(r"\s*(\+|&| and |/)\s*", text):
        parts = sorted(p.strip() for p in re.split(r"\s*(?:\+|&| and |/)\s*", text) if p.strip())
        text = " + ".join(parts)
    return text


def _read(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel, dtype=str, keep_default_na=False)


@lru_cache(maxsize=1)
def _tables():
    aliases = _read("data/lit/analyte_aliases.csv")
    aliases["key"] = aliases["name"].map(_norm)
    dup = aliases["key"].duplicated(keep=False)
    if dup.any():
        raise ValueError(f"measured-name aliases that normalise alike: {aliases.loc[dup, 'name'].tolist()}")
    rows = _read("data/group_expansion.csv")
    by_active = rows.groupby("active_key")["row_name"].agg(list)
    by_row = rows.groupby("row_name")["active_key"].agg(list)
    cov = _read("outputs/coverage.csv")
    return (aliases.set_index("key"), _read("data/study24/pesticide_synonyms.csv"), _read("data/aliases.csv"),
            by_active, by_row, cov)


def _row_of(parent: str) -> str | None:
    rows = _tables()[3].get(parent, [])
    return rows[0] if len(rows) == 1 else None       # a parent spread over several rows (HCH) has no single row


def _variants(key: str) -> list[str]:
    """Spellings of the same name tried when the name as written is unknown (DEV-10): a trailing parenthetical gloss
    dropped ("endosulfan sulfate (endo-so4)"), a plural s dropped ("σhchs"), and a leading t- or σ read as total."""
    out = [key]
    bare = re.sub(r"\s*\([^()]*\)\s*$", "", key).strip()
    for k in (bare,):
        if k and k not in out:
            out.append(k)
    for k in list(out):
        for v in (re.sub(r"s$", "", k) if len(k) > 4 else k,
                  re.sub(r"^t-", "total ", k), re.sub(r"^σ", "total ", k)):
            if v not in out:
                out.append(v)
    for k in list(out):
        v = re.sub(r"s$", "", k) if len(k) > 4 else k
        if v not in out:
            out.append(v)
    return out


def resolve_analyte(name) -> AnalyteMatch:
    first = _resolve_one(name, _norm(name))
    if first.kind != "unmatched":
        return first
    for key in _variants(_norm(name))[1:]:
        m = _resolve_one(name, key)
        if m.kind != "unmatched":
            return m
    return first


def _resolve_one(name, key) -> AnalyteMatch:
    aliases, synonyms, v1_aliases, _, _, cov = _tables()
    if key in aliases.index:
        a = aliases.loc[key]
        return AnalyteMatch(str(name), a["parent_key"] or None, a["kind"], a["is10500_row"] or None)
    parent = (resolve(name, synonyms, v1_aliases) if key == _norm(name) else None) or resolve(key, synonyms, v1_aliases)
    if parent is None:
        if key in set(cov["active_key"].str.casefold()):
            parent = key
        elif key in set(cov["family"].str.casefold()):
            parent = key
    if parent is None:
        return AnalyteMatch(str(name), None, "unmatched", None)
    return AnalyteMatch(str(name), parent, "parent", _row_of(parent) or _row_of(family_of(parent)))


def sum_members(match: AnalyteMatch) -> list[str]:
    """Census keys a measured row tested: every active of a summed IS 10500 row for a sum, else the parent."""
    if match.kind in ("unmatched", "class_total") or match.parent_key is None:
        return []
    if match.kind == "sum" and match.is10500_row:
        return sorted(set(_tables()[4].get(match.is10500_row, [match.parent_key])))
    return [match.parent_key]


def family_of(key: str) -> str:
    cov = _tables()[5]
    hit = cov.loc[cov["active_key"] == key, "family"]
    return hit.iloc[0] if len(hit) else key


def _family_rows(key: str | None) -> pd.DataFrame | None:
    if key is None:
        raise ValueError("an unmatched analyte has no census state")
    cov = _tables()[5]
    fam = family_of(key)
    rows = cov[cov["family"] == fam]
    return rows if len(rows) else None


def census_state(parent_key: str | None) -> str:
    rows = _family_rows(parent_key)
    if rows is None:
        return "not_in_census"
    if not (rows["on_registered"] == "True").any():
        return "not_registered"
    if (rows["is10500"] == "not_classified").all():
        return "not_classified"
    if (rows["is10500"] == "named_limit").any():
        return "named_is10500"
    return "neither" if (rows["who"] == "not_covered").all() else "who_only"


def v1_status(parent_key: str) -> str:
    rows = _family_rows(parent_key)
    if rows is None:
        return "not_in_census"
    present = set(rows["status"])
    return next((s for s in _STATUS_ORDER if s in present), sorted(present)[0])


def who_guideline_value(parent_key: str | None) -> float | None:
    """The family's WHO guideline value (Tables 8.14/8.19 only), or None."""
    if parent_key is None:
        return None
    rows = _family_rows(parent_key)
    if rows is None:
        return None
    gv = rows[(rows["who"] == "guideline_value") & (rows["who_value_ug_l"] != "")]
    return float(gv["who_value_ug_l"].iloc[0]) if len(gv) else None
