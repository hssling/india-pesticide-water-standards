"""Row flags and the summary tables of the measured-concentration layer (study 32 extension, plan v0.2).

`flag_rows` adds, to each extraction row, the resolved analyte, its census state and v1 status, values in ug/L and, for each
benchmark, a detection state and a flag. A cell it cannot read never stops the table: the row gets an `issue` note
(`unit_refused`, `value_unparsed`, `detected_no_with_value`, `water_type_unknown`, `sampling_year_missing`) and its flags
are `cannot_judge`. Values: blank, NaN and "ND"/"BDL" are missing; "<x" is a non-detect at x; a decimal comma is read;
negative or non-finite values are refused. `detected` is three-way (yes / no / unknown); a blank with a reported value is a
detection, a "no" with a reported value is a contradiction for the verifier.

Era: a row whose sampling ended before 2000 is `before_2000` (listed in the supplement only); otherwise the era is set by
the first sampling year, clipped to 2000. `table2` and `table3` use only the two eras.

`table2` summarises by parent x census state x v1 status x water type; water types are never pooled, central values are
never averaged, and samples are counted once per study, State, district and parent (a study's alpha-, beta- and delta-HCH
rows share their water samples). `table3` sets the top registered families by 2024-25 tonnage (ranked on the lower bound,
upper bound shown) against how many studies tested them, by era; a measured sum counts every active of its IS 10500 row as
tested (aldrin + dieldrin tests both); a family never tested shows 0.
"""
import math
import re

import pandas as pd

from pws.lit.analytes import census_state, family_of, resolve_analyte, sum_members, v1_status
from pws.lit.eligibility import era, first_year, is_source_water, normalise_water_type
from pws.lit.exceed import benchmarks, detection_state, exceed_flag, match_for, to_ugL

BENCHMARKS = ("is10500", "benchmark_0_1", "who_gv")
_DETECTION_COL = {"is10500": "detection_is10500", "benchmark_0_1": "detection_0_1", "who_gv": "detection_who"}
FLAGS = ("above", "not_above", "cannot_judge")
ERAS = ("2000-2014", "2015-")
_MISSING = {"", "nan", "na", "n/a", "none", "-", "--", "nr", "not reported"}
_ND = {"nd", "bdl", "bql", "bloq", "not detected", "below detection limit", "<lod", "<loq", "< lod", "< loq"}
_YES = {"yes", "y", "true", "1", "detected", "d"}
_NO = {"no", "n", "false", "0", "nd", "bdl", "not detected", "below detection limit"}


def _blank(cell) -> bool:
    return cell is None or (isinstance(cell, float) and math.isnan(cell)) or str(cell).strip().casefold() in _MISSING


def _is_nd(cell) -> bool:
    return not _blank(cell) and str(cell).strip().casefold() in _ND


def parse_value(cell) -> tuple[float | None, float | None]:
    """(value, less_than): a number, or a '<x' non-detect limit, or (None, None) for blank/ND. Raises ValueError for text,
    negative or non-finite values."""
    if _blank(cell) or _is_nd(cell):
        return None, None
    text = str(cell).strip().replace(" ", "")
    lt = text.startswith("<")
    text = text.lstrip("<").lstrip("=")
    if re.fullmatch(r"\d+,\d+", text):
        text = text.replace(",", ".")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"value {cell!r} is not a number") from None
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"value {cell!r} is not a finite, non-negative concentration")
    return (None, value) if lt else (value, None)


def parse_detected(cell) -> bool | None:
    if _blank(cell):
        return None
    text = str(cell).strip().casefold()
    if text in _NO:
        return False
    if text in _YES or re.match(r"(yes|detected)\b", text):
        return True
    return None


def _era_of(row) -> str:
    start, end = first_year(row["sampling_start"]), first_year(row["sampling_end"])
    if start is None and end is None:
        return "unknown"
    if (end if end is not None else start) < 2000:
        return "before_2000"
    return era(max(start if start is not None else end, 2000))


def _to_ug(cell, unit, issues) -> tuple[float | None, float | None]:
    try:
        value, lt = parse_value(cell)
    except ValueError:
        issues.append("value_unparsed")
        return None, None
    try:
        conv = lambda v: None if v is None else round(to_ugL(v, unit), 10)   # noqa: E731
        return conv(value), conv(lt)
    except ValueError:
        if value is not None or lt is not None:
            issues.append("unit_refused")
        return None, None


_RANGE = re.compile(r"\s*([0-9.]+)\s*[-\u2013]\s*([0-9.]+)\s*")


def _lod_to_ug(cell, unit, issues) -> tuple[float | None, float | None]:
    """The detection limit in ug/L. A range ('0.1-1', one limit for several analytes) stands for its upper end, the
    limit the row can be sure of. An LOD that cannot be read is noted as `lod_unparsed`, never a value problem: it only
    weakens a non-detect, it never blocks judging a measured maximum."""
    m = None if _blank(cell) else _RANGE.fullmatch(str(cell))
    if m:
        cell = m.group(2)
    try:
        value, lt = parse_value(cell)
        conv = lambda v: None if v is None else round(to_ugL(v, unit), 10)   # noqa: E731
        return conv(value), conv(lt)
    except ValueError:
        issues.append("lod_unparsed")
        return None, None


def _flag_one(row: pd.Series) -> dict:
    issues: list[str] = []
    analyte = resolve_analyte(row["analyte_reported"])
    parent = analyte.parent_key
    out = {"parent_key": parent or f"{analyte.kind}:{str(row['analyte_reported']).strip()}", "kind": analyte.kind,
           "is10500_row": analyte.is10500_row, "tested_keys": ";".join(sum_members(analyte)),
           "census_state": census_state(parent) if parent else analyte.kind,
           "v1_status": v1_status(parent) if parent else analyte.kind}
    try:
        out["water_type_std"] = normalise_water_type(row["water_type"])
        out["source_water"] = is_source_water(out["water_type_std"])
    except ValueError:
        issues.append("water_type_unknown")
        out["water_type_std"], out["source_water"] = "unknown", None
    out["era"] = _era_of(row)
    if out["era"] == "unknown":
        issues.append("sampling_year_missing")
    n_issues = len(issues)
    max_ug, max_lt = _to_ug(row["max_value"], row["value_unit"], issues)
    lod_unit = row["lod_unit"] if not _blank(row["lod_unit"]) else row["value_unit"]
    lod_ug, lod_lt = _lod_to_ug(row["lod_value"], lod_unit, issues)
    lod_ug = lod_ug if lod_ug is not None else (lod_lt if lod_lt is not None else max_lt)
    value_problem = any(i in ("value_unparsed", "unit_refused") for i in issues[n_issues:])
    detected = parse_detected(row["detected"])
    if detected is None:
        if max_ug is not None:
            detected = True
        elif max_lt is not None or _is_nd(row["max_value"]):
            detected = False
    if detected is False and max_ug is not None and max_ug > 0:
        issues.append("detected_no_with_value")
    value_problem = value_problem or "detected_no_with_value" in issues[n_issues:]
    out["max_ugL"], out["lod_ugL"] = max_ug, lod_ug
    limits = benchmarks(parent, analyte.is10500_row)
    for b in BENCHMARKS:
        det = detection_state(True, detected, lod_ug, limits[b])
        out[_DETECTION_COL[b]] = det
        out[f"{b}_value"] = limits[b]
        out[f"{b}_flag"] = "cannot_judge" if value_problem else exceed_flag(max_ug, det, match_for(analyte, b), limits[b])
    out["issue"] = ";".join(issues)
    return out


FLAG_COLUMNS = ("parent_key", "kind", "is10500_row", "tested_keys", "census_state", "v1_status", "water_type_std",
                "source_water", "era", "max_ugL", "lod_ugL", *(_DETECTION_COL[b] for b in BENCHMARKS),
                *(f"{b}_{s}" for b in BENCHMARKS for s in ("value", "flag")), "issue")


def flag_rows(rows: pd.DataFrame) -> pd.DataFrame:
    if rows.empty:
        return pd.concat([rows, pd.DataFrame(columns=list(FLAG_COLUMNS))], axis=1)
    flags = pd.DataFrame([_flag_one(r) for _, r in rows.iterrows()], index=rows.index)
    return pd.concat([rows, flags], axis=1)


def _joined(values) -> str:
    return ";".join(sorted({str(v) for v in values if not _blank(v)}))


def table2(flagged: pd.DataFrame) -> pd.DataFrame:
    f = flagged[flagged["era"].isin(ERAS)].copy()
    for col in ("n_samples", "detection_frequency", "per_sample_counts_above_0_1"):
        f[col] = pd.to_numeric(f[col], errors="coerce")
    out = []
    keys = ["parent_key", "census_state", "v1_status", "water_type_std"]
    for (parent, state, status, water), g in f.groupby(keys, sort=True):
        place = g.groupby(["study_id", "state", "district"])          # one study's isomer rows share their samples
        rec = {"parent_key": parent, "census_state": state, "v1_status": status, "water_type": water,
               "source_water": g["source_water"].iloc[0], "n_studies": g["study_id"].nunique(),
               "states": _joined(g["state"]), "samples": place["n_samples"].max().sum(min_count=1),
               "detection_frequency_min": g["detection_frequency"].min(),
               "detection_frequency_max": g["detection_frequency"].max(),
               "central_types": _joined(g["central_type"]),
               "per_sample_above_0_1": place["per_sample_counts_above_0_1"].max().sum(min_count=1),
               "rows_with_issue": int((g["issue"] != "").sum())}
        for b in BENCHMARKS:
            for flag in FLAGS:
                rec[f"{b}_{flag}"] = int((g[f"{b}_flag"] == flag).sum())
        out.append(rec)
    return pd.DataFrame(out)


def table3(flagged: pd.DataFrame, tonnage: pd.DataFrame, top_n: int = 30, registered_only: bool = True) -> pd.DataFrame:
    t = tonnage.copy()
    t["census_state"] = t["family"].map(census_state)
    if registered_only:
        t = t[~t["census_state"].isin(["not_registered", "not_classified", "not_in_census"])]
    t = t.sort_values(["lower_t", "upper_t", "family"], ascending=[False, False, True]).head(top_n).reset_index(drop=True)
    t.insert(0, "rank", range(1, len(t) + 1))
    tested = pd.DataFrame(columns=["study_id", "era", "family"])
    if not flagged.empty:
        f = flagged[flagged["era"].isin(ERAS)][["study_id", "era", "tested_keys"]].copy()
        f["key"] = f["tested_keys"].str.split(";")
        f = f.explode("key")
        f = f[f["key"].fillna("") != ""]
        f["family"] = f["key"].map(family_of)
        tested = f[["study_id", "era", "family"]]
    for e in ERAS:
        counts = tested[tested["era"] == e].groupby("family")["study_id"].nunique()
        t[f"studies_{e}"] = t["family"].map(counts).fillna(0).astype(int)
    t["studies_total"] = t["family"].map(tested.groupby("family")["study_id"].nunique()).fillna(0).astype(int)
    return t


def panel_incomplete(rows: pd.DataFrame) -> pd.DataFrame:
    """Studies with fewer extraction rows than the analytes they say they tested (the plan requires one row per analyte
    tested, detected or not); the verifier completes them."""
    g = rows.assign(_n=pd.to_numeric(rows["analytes_tested"], errors="coerce")).groupby("study_id")
    out = pd.DataFrame({"rows": g["analyte_reported"].nunique(), "analytes_tested": g["_n"].max()}).reset_index()
    return out[out["rows"] < out["analytes_tested"]].reset_index(drop=True)
