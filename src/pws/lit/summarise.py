"""Row flags and the summary tables of the measured-concentration layer (study 32 extension, plan v0.2).

`flag_rows` adds, to each extraction row, the resolved analyte, its census state, values in ug/L and, for each benchmark, a
detection state and a flag. `table2` summarises by parent x census state x water type; water types are never pooled and
central values (means and medians mixed across studies) are never averaged: only their types are listed. `table3` sets the
top registered actives by 2024-25 tonnage (ranked on the lower bound, single-active rows) against how many studies tested
them, by sampling era; an active never tested shows 0.
"""
import pandas as pd

from pws.lit.analytes import census_state, resolve_analyte
from pws.lit.eligibility import era, is_source_water
from pws.lit.exceed import benchmarks, detection_state, exceed_flag, match_for, to_ugL

BENCHMARKS = ("is10500", "benchmark_0_1", "who_gv")
_DETECTION_COL = {"is10500": "detection_is10500", "benchmark_0_1": "detection_0_1", "who_gv": "detection_who"}
FLAGS = ("above", "not_above", "cannot_judge")
ERAS = ("2000-2014", "2015-")


def _num(value):
    return None if str(value).strip() == "" else float(value)


def _flag_one(row: pd.Series) -> dict:
    analyte = resolve_analyte(row["analyte_reported"])
    out = {"parent_key": analyte.parent_key or f"unmatched:{row['analyte_reported']}", "kind": analyte.kind,
           "is10500_row": analyte.is10500_row,
           "census_state": census_state(analyte.parent_key) if analyte.parent_key else "unmatched",
           "source_water": is_source_water(row["water_type"]), "era": era(row["sampling_start"])}
    max_v, lod_v = _num(row["max_value"]), _num(row["lod_value"])
    out["max_ugL"] = None if max_v is None else round(to_ugL(max_v, row["value_unit"]), 10)
    out["lod_ugL"] = None if lod_v is None else round(to_ugL(lod_v, row["lod_unit"]), 10)
    limits = benchmarks(analyte.parent_key, analyte.is10500_row)
    detected = str(row["detected"]).strip().casefold() == "yes"
    for b in BENCHMARKS:
        det = detection_state(True, detected, out["lod_ugL"], limits[b])
        out[_DETECTION_COL[b]] = det
        out[f"{b}_value"] = limits[b]
        out[f"{b}_flag"] = exceed_flag(out["max_ugL"], det, match_for(analyte, b), limits[b])
    return out


def flag_rows(rows: pd.DataFrame) -> pd.DataFrame:
    flags = pd.DataFrame([_flag_one(r) for _, r in rows.iterrows()], index=rows.index)
    return pd.concat([rows, flags], axis=1)


def _joined(values) -> str:
    return ";".join(sorted({str(v) for v in values if str(v).strip()}))


def table2(flagged: pd.DataFrame) -> pd.DataFrame:
    f = flagged.copy()
    for col in ("n_samples", "detection_frequency", "per_sample_counts_above_0_1"):
        f[col] = pd.to_numeric(f[col], errors="coerce")
    out = []
    for (parent, state, water), g in f.groupby(["parent_key", "census_state", "water_type"], sort=True):
        rec = {"parent_key": parent, "census_state": state, "water_type": water,
               "source_water": bool(g["source_water"].iloc[0]), "n_studies": g["study_id"].nunique(),
               "states": _joined(g["state"]), "samples": g["n_samples"].sum(min_count=1),
               "detection_frequency_min": g["detection_frequency"].min(),
               "detection_frequency_max": g["detection_frequency"].max(),
               "central_types": _joined(g["central_type"]),
               "per_sample_above_0_1": g["per_sample_counts_above_0_1"].sum(min_count=1)}
        for b in BENCHMARKS:
            for flag in FLAGS:
                rec[f"{b}_{flag}"] = int((g[f"{b}_flag"] == flag).sum())
        out.append(rec)
    return pd.DataFrame(out)


def table3(flagged: pd.DataFrame, tonnage: pd.DataFrame, top_n: int = 30) -> pd.DataFrame:
    t = tonnage.copy()
    t["census_state"] = t["family"].map(census_state)
    t = t[~t["census_state"].isin(["not_registered", "not_classified"])]
    t = t.sort_values(["lower_t", "upper_t", "family"], ascending=[False, False, True]).head(top_n).reset_index(drop=True)
    t.insert(0, "rank", range(1, len(t) + 1))
    for e in ERAS:
        tested = flagged[flagged["era"] == e].groupby("parent_key")["study_id"].nunique()
        t[f"studies_{e}"] = t["family"].map(tested).fillna(0).astype(int)
    t["studies_total"] = t["family"].map(flagged.groupby("parent_key")["study_id"].nunique()).fillna(0).astype(int)
    return t
