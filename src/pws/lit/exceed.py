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

import math
import re

from pws.lit.analytes import AnalyteMatch, who_guideline_value

ROOT = Path(__file__).resolve().parents[3]
BENCHMARK_0_1 = 0.1
IS10500_SUM_ROWS = frozenset({"DDT", "Endosulfan", "Aldrin/ Dieldrin"})
# WHO guideline values defined for a sum (DDT and metabolites; aldrin and dieldrin combined; atrazine and its
# chloro-s-triazine metabolites)
WHO_SUM_PARENTS = frozenset({"ddt", "aldrin", "dieldrin", "atrazine"})
_FACTORS = {"ug/l": 1.0, "ppb": 1.0, "ng/l": 0.001, "ppt": 0.001, "mg/l": 1000.0, "ppm": 1000.0,
            "ng/ml": 1.0, "ug/ml": 1000.0, "mg/ml": 1e6}
_WORDS = (("micrograms", "ug"), ("microgram", "ug"), ("nanograms", "ng"), ("nanogram", "ng"), ("milligrams", "mg"),
          ("milligram", "mg"), ("litres", "l"), ("liters", "l"), ("litre", "l"), ("liter", "l"), ("dm3", "l"),
          ("mcg", "ug"), ("µ", "u"), ("μ", "u"), ("−", "-"), ("⁻¹", "-1"), ("⁻", "-"), ("¹", "1"))


def _unit_key(unit: str) -> str:
    u = re.sub(r"\(.*?\)", "", str(unit)).strip().casefold()
    for k, v in _WORDS:
        u = u.replace(k, v)
    u = re.sub(r"[\s·.]+", " ", u).strip()
    u = re.sub(r"\s*(?:/|\bper\b)\s*", "/", u)
    u = re.sub(r"^(ng|ug|mg)\s*(l|ml)\s*-\s*1$", r"\1/\2", u)
    return u.replace(" ", "")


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
    is_limits, _ = _limits()
    return {"is10500": is_limits.get(is10500_row) if is10500_row else None, "benchmark_0_1": BENCHMARK_0_1,
            "who_gv": who_guideline_value(parent_key)}


def match_for(analyte: AnalyteMatch, benchmark: str) -> str:
    kind, parent = analyte.kind, analyte.parent_key
    if kind in ("unmatched", "class_total"):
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


def _missing(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


def detection_state(tested: bool, detected: bool | None, lod_ugL: float | None, benchmark: float | None) -> str:
    """not_tested, detected, not_detected (LOD at or below the benchmark), not_detected_lod_high (LOD above it, or not
    stated) or detection_unknown (the study does not say whether the analyte was found)."""
    if not tested:
        return "not_tested"
    if detected is None:
        return "detection_unknown"
    if detected:
        return "detected"
    if _missing(lod_ugL) or benchmark is None or lod_ugL > benchmark:
        return "not_detected_lod_high"
    return "not_detected"


def exceed_flag(max_ugL: float | None, detection: str, match: str, benchmark: float | None) -> str:
    if detection == "not_tested":
        raise ValueError("a pesticide that was not tested gets no benchmark flag")
    if max_ugL is not None and not math.isfinite(max_ugL):
        raise ValueError(f"maximum {max_ugL!r} is not a finite concentration")
    if benchmark is None or match == "none" or detection in ("not_detected_lod_high", "detection_unknown"):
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
