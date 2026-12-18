"""One line per included study, the candidate pairs that may report the same samples, and which of a duplicate group is
kept (study 32 Phase 2, plan v0.2)."""
import itertools

import pandas as pd

from pws.lit.eligibility import FIRST_YEAR, era, first_year
from pws.lit.ft import MULTIPLE, state_of

TABLE_COLUMNS = ["study_id", "key", "pub_year", "authors", "states", "districts", "sampling_start", "sampling_end",
                 "n_samples", "analytes_tested", "era"]


def _split(cell) -> list[str]:
    return [p.strip() for p in str(cell or "").split(";") if p.strip()]


def _states_and_districts(group) -> tuple[set, set]:
    """Canonical States and district names; a pooled row (`multiple`) lists `State: district` pairs in `district`."""
    states, districts = set(), set()
    for state, district in zip(group["state"], group["district"]):
        canonical = state_of(state)
        for part in _split(district):
            if canonical == MULTIPLE and ":" in part:
                named, _, place = part.partition(":")
                if state_of(named) not in (None, MULTIPLE):
                    states.add(state_of(named))
                if place.strip():
                    districts.add(place.strip())
            elif canonical != MULTIPLE:
                districts.add(part)
        if canonical not in (None, MULTIPLE):
            states.add(canonical)
    return states, districts


def _number(series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def study_table(rows: pd.DataFrame, records: pd.DataFrame) -> pd.DataFrame:
    """One line per study_id. n_samples is summed over the study's State x water type strata (each stratum counted once:
    every analyte row of a stratum repeats its sample count); years are the earliest start and the latest end."""
    meta = records.drop_duplicates("key").set_index("key") if len(records) else pd.DataFrame()
    out = []
    for study_id, g in rows.groupby("study_id", sort=True):
        states, districts = _states_and_districts(g)
        strata = g.assign(_n=_number(g["n_samples"])).groupby(["state", "water_type"])["_n"].max()
        starts = [y for y in (first_year(v) for v in g["sampling_start"]) if y is not None]
        ends = [y for y in (first_year(v) for v in g["sampling_end"]) if y is not None] or starts
        start, end = (min(starts) if starts else None), (max(ends) if ends else None)
        key = g["key"].iloc[0] if "key" in g.columns else study_id
        out.append({"study_id": study_id, "key": key,
                    "pub_year": meta.loc[key, "year"] if key in meta.index and "year" in meta.columns else "",
                    "authors": meta.loc[key, "authors"] if key in meta.index and "authors" in meta.columns else "",
                    "states": ";".join(sorted(states)), "districts": ";".join(sorted(districts)),
                    "sampling_start": start, "sampling_end": end, "n_samples": int(strata.sum()) if strata.notna().any()
                    else None, "analytes_tested": _number(g["analytes_tested"]).max(),
                    "era": era(str(start)) if start is not None and start >= FIRST_YEAR else ""})
    return pd.DataFrame(out, columns=TABLE_COLUMNS)


def duplicate_candidates(table: pd.DataFrame) -> pd.DataFrame:
    """Pairs sharing a canonical State and overlapping sampling years and sharing a district or an author surname."""
    out = []
    for (_, a), (_, b) in itertools.combinations(table.iterrows(), 2):
        shared_states = set(_split(a["states"])) & set(_split(b["states"]))
        try:
            overlap = int(a["sampling_start"]) <= int(b["sampling_end"]) and int(b["sampling_start"]) <= int(a["sampling_end"])
        except (TypeError, ValueError):
            overlap = False
        if not shared_states or not overlap:
            continue
        lower = lambda cell: {x.casefold() for x in _split(cell)}  # noqa: E731
        districts = lower(a["districts"]) & lower(b["districts"])
        names = {x for x in _split(a["authors"]) if x.casefold() in lower(b["authors"])}
        if districts or names:
            why = [f"State {', '.join(sorted(shared_states))}", "sampling years overlap"]
            why += [f"district {', '.join(sorted(districts))}"] if districts else []
            why += [f"author {', '.join(sorted(names))}"] if names else []
            out.append({"study_a": a["study_id"], "study_b": b["study_id"], "why": "; ".join(why)})
    return pd.DataFrame(out, columns=["study_a", "study_b", "why"])


def keep_one(group: pd.DataFrame) -> str:
    """The study kept from a group reporting the same samples: most analytes x samples, then the earliest publication,
    then the lowest study_id."""
    g = group.assign(_size=-(_number(group["analytes_tested"]).fillna(0) * _number(group["n_samples"]).fillna(0)),
                     _year=_number(group["pub_year"]).fillna(9999))
    return g.sort_values(["_size", "_year", "study_id"]).iloc[0]["study_id"]
