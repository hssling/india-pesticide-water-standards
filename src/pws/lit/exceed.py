"""Units, detection states and benchmark flags for measured concentrations (study 32 extension, plan v0.2).

Benchmarks: the IS 10500 named limit (where one exists); 0.1 ug/L per pesticide (the packaged-water and EU benchmark, never
a legal limit for tap water); the WHO guideline value (Tables 8.14/8.19 only, where one exists).

How a measured analyte relates to a benchmark (`match_for`):
- `exact`     the analyte is what the limit is defined for;
- `component` the analyte is one part of what the limit sums (p,p'-DDE under the DDT row): a value above the limit proves the
              sum is above it; a value below proves nothing;
- `sum`       the analyte is a sum of things the limit applies to one by one (total HCH against 0.1 ug/L per pesticide): a sum
              at or below the limit proves every member is; a sum above proves nothing about any one member;
- `none`      no comparison is possible.
Equal to the limit is not above it. A non-detect clears a benchmark only when the stated LOD is at or below it.
"""
from functools import lru_cache
from pathlib import Path

import pandas as pd

from pws.lit.analytes import AnalyteMatch

ROOT = Path(__file__).resolve().parents[3]
BENCHMARK_0_1 = 0.1
IS10500_SUM_ROWS = frozenset({"DDT", "Endosulfan", "Aldrin/ Dieldrin"})
# WHO guideline values defined for a sum (DDT and metabolites; aldrin and dieldrin combined; atrazine and its
# chloro-s-triazine metabolites)
WHO_SUM_PARENTS = frozenset({"ddt", "aldrin", "dieldrin", "atrazine"})
_FACTORS = {"ug/l": 1.0, "ppb": 1.0, "ng/l": 0.001, "ppt": 0.001, "mg/l": 1000.0, "ppm": 1000.0}


def _unit_key(unit: str) -> str:
    u = str(unit).strip().casefold().replace("µ", "u").replace("μ", "u").replace(" ", "")
    return u.replace("l-1", "/l").replace("/litre", "/l").replace("/liter", "/l").replace("//", "/")


def to_ugL(value: float, unit: str) -> float:
    key = _unit_key(unit)
    if key not in _FACTORS:
        raise ValueError(f"unit {unit!r} is not a water concentration (mass per volume); refused, not converted")
    return float(value) * _FACTORS[key]


@lru_cache(maxsize=1)
def _limits():
    is_rows = pd.read_csv(ROOT / "data/is10500_table5.csv", dtype=str, keep_default_na=False)
    cov = pd.read_csv(ROOT / "outputs/coverage.csv", dtype=str, keep_default_na=False).set_index("active_key")
    return dict(zip(is_rows["pesticide"], is_rows["limit_ug_l"].astype(float))), cov


def benchmarks(parent_key: str | None, is10500_row: str | None) -> dict[str, float | None]:
    is_limits, cov = _limits()
    who = None
    if parent_key in cov.index and cov.loc[parent_key, "who"] == "guideline_value" and cov.loc[parent_key, "who_value_ug_l"]:
        who = float(cov.loc[parent_key, "who_value_ug_l"])
    return {"is10500": is_limits.get(is10500_row) if is10500_row else None, "benchmark_0_1": BENCHMARK_0_1, "who_gv": who}


def match_for(analyte: AnalyteMatch, benchmark: str) -> str:
    kind, parent = analyte.kind, analyte.parent_key
    if kind == "unmatched":
        return "none"
    if benchmark == "is10500":
        if analyte.is10500_row is None:
            return "none"
        if analyte.is10500_row in IS10500_SUM_ROWS:
            return "exact" if kind == "sum" else "component"
        return "exact" if kind in ("parent", "isomer") else "component"
    if benchmark == "benchmark_0_1":
        return "sum" if kind == "sum" else "exact"
    if benchmark == "who_gv":
        if parent in WHO_SUM_PARENTS:
            return "exact" if kind == "sum" else "component"
        return {"parent": "exact", "isomer": "component", "sum": "sum"}.get(kind, "none")
    raise ValueError(f"unknown benchmark {benchmark!r}")


def detection_state(tested: bool, detected: bool | None, lod_ugL: float | None, benchmark: float | None) -> str:
    if not tested:
        return "not_tested"
    if detected:
        return "detected"
    if lod_ugL is None or benchmark is None or lod_ugL > benchmark:
        return "not_detected_lod_high"
    return "not_detected"


def exceed_flag(max_ugL: float | None, detection: str, match: str, benchmark: float | None) -> str:
    if detection == "not_tested":
        raise ValueError("a pesticide that was not tested gets no benchmark flag")
    if benchmark is None or match == "none" or detection == "not_detected_lod_high":
        return "cannot_judge"
    if detection == "not_detected":
        low = True
    elif max_ugL is None:
        return "cannot_judge"
    else:
        low = max_ugL <= benchmark
    if match == "exact":
        return "not_above" if low else "above"
    if match == "component":
        return "cannot_judge" if low else "above"
    if match == "sum":
        return "not_above" if low else "cannot_judge"
    raise ValueError(f"unknown match {match!r}")
