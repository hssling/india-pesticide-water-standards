"""Population context by State/UT (study 32 extension, plan v0.2): NFHS-5 drinking-water source and treatment, and DPPQS
State-wise chemical pesticide consumption. Ecological and descriptive (ranks only); no individual linkage.

NFHS-5 comes from the DHS Program API (survey IA2020DHS, subnational breakdown), population-based indicators that share one
denominator (de jure population), so they can be added: groundwater main source = tubewell/borehole (WS_SRCE_P_TUB) +
protected well (WS_SRCE_P_PWL) + unprotected well (WS_SRCE_P_UWL). The API also returns five pre-2019/pre-2000 composite
units (for example "Jammu, Kashmir & Ladakh", "Bihar, inc Jharkhand") next to their constituents ("..Jammu & Kashmir"):
keeping both would count those populations twice, so the composites are dropped, leaving 36 units (28 States, 8 UTs).

DPPQS figures are in "M.T. (Tech. Grade/Formulation)": States report on different bases, so tonnages are not comparable
across States and are used as ranks only. "NR" (not reported) and "Organic State" (Sikkim) are kept as notes, not zeros.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
CANONICAL_UNITS = (
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman & Nicobar", "Chandigarh",
    "Dadra & Nagar Haveli & Daman & Diu", "Delhi", "Jammu & Kashmir", "Ladakh", "Lakshadweep", "Puducherry")
DHS_COMPOSITES = frozenset({"Andhra Pradesh including Telangana", "Bihar, inc Jharkhand",
                            "Madhya Pradesh, inc Chhattisgarh", "Uttar Pradesh, inc Uttarakhand",
                            "Jammu, Kashmir & Ladakh"})
_RENAME = {"Andaman and Nicobar Islands": "Andaman & Nicobar", "New Delhi": "Delhi", "Pondicherry": "Puducherry",
           "Dadra and Nagar Haveli, Daman and Diu": "Dadra & Nagar Haveli & Daman & Diu"}
NFHS5_INDICATORS = {"WS_SRCE_P_TUB": "tubewell_pct", "WS_SRCE_P_PWL": "protected_well_pct",
                    "WS_SRCE_P_UWL": "unprotected_well_pct", "WS_SRCE_P_SRF": "surface_water_pct",
                    "WS_SRCE_P_PIP": "piped_dwelling_pct", "WS_WTRT_P_NTR": "no_treatment_pct"}
NFHS5_SOURCE = "DHS Program API, NFHS-5 (IA2020DHS), subnational"
NFHS5_CSV = ROOT / "data" / "context" / "nfhs5_state_water.csv"
DPPQS_CSV = ROOT / "data" / "context" / "dppqs_state_consumption.csv"
DPPQS_YEARS = ("2021_22", "2022_23", "2023_24", "2024_25", "2025_26")


def canonical(label: str) -> str:
    name = str(label).strip().lstrip(".")
    return _RENAME.get(name, name)


def build_nfhs5_water(api_json: dict) -> pd.DataFrame:
    rows = [r for r in api_json["Data"] if r["CharacteristicLabel"] not in DHS_COMPOSITES
            and r["IndicatorId"] in NFHS5_INDICATORS]
    long = pd.DataFrame({"state": [canonical(r["CharacteristicLabel"]) for r in rows],
                         "col": [NFHS5_INDICATORS[r["IndicatorId"]] for r in rows],
                         "value": [float(r["Value"]) for r in rows]})
    if long.duplicated(["state", "col"]).any():
        raise ValueError("a State has two values for one indicator: a composite unit was not dropped")
    wide = long.pivot(index="state", columns="col", values="value").reset_index()
    wide["groundwater_main_source_pct"] = wide[["tubewell_pct", "protected_well_pct", "unprotected_well_pct"]].sum(axis=1, min_count=3)
    wide["source_doc"] = NFHS5_SOURCE
    wide["indicators"] = ";".join(NFHS5_INDICATORS)
    return wide


def load_nfhs5_water() -> pd.DataFrame:
    return pd.read_csv(NFHS5_CSV)


def dppqs_value(cell) -> float:
    try:
        return float(cell)
    except (TypeError, ValueError):
        return float("nan")


def build_dppqs_state(xlsx_path) -> pd.DataFrame:
    sheet = pd.read_excel(xlsx_path, header=None, dtype=str)
    header = sheet.iloc[3].tolist()
    if header[2:7] != ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]:
        raise ValueError(f"unexpected DPPQS year header {header}")
    body = sheet.iloc[5:]
    body = body[body[0].fillna("").str.fullmatch(r"\d+")]
    out = pd.DataFrame({"state": body[1].map(canonical)})
    for i, year in enumerate(DPPQS_YEARS, start=2):
        raw = body[i].fillna("").str.strip()
        out[f"t_{year}"] = raw.map(dppqs_value)
        out[f"note_{year}"] = raw.where(out[f"t_{year}"].isna(), "")
    out["unit"] = "M.T. (Tech. Grade/Formulation)"
    return out.reset_index(drop=True)


def load_dppqs_state() -> pd.DataFrame:
    return pd.read_csv(DPPQS_CSV, keep_default_na=False, na_values=[""],
                       dtype={f"note_{y}": str for y in DPPQS_YEARS}).fillna({f"note_{y}": "" for y in DPPQS_YEARS})


def state_ranks(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for col in cols:
        out[f"{col}_rank"] = out[col].rank(method="min", ascending=False).astype("Int64")
    return out
