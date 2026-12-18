"""Phase 3 review fix (study 32): what was found, at what concentration.

table4      one row per census family detected at least once in the given water type (drinking or source), analysed rows
            only (sampled 2000 or later), matched families only (unmatched names and class totals are in sheet S2.7):
            studies and rows with a detection, rows measured, the highest reported maximum in ug/L of any member row and
            the study that reported it, the detection-frequency range, and the IS 10500 and WHO values that apply.
            A family maximum mixes isomers and metabolites; it describes the evidence, it is not a family concentration.
above_rows  every drinking-water row above its IS 10500 value, with the study, place, period, value and limit.
Writes outputs/lit/table4.csv, table4_source.csv and above_rows.csv.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WATER = {"drinking": "False", "source": "True"}


def _analysed(flagged: pd.DataFrame, water: str) -> pd.DataFrame:
    f = flagged[(flagged["era"] != "before_2000") & (flagged["source_water"] == WATER[water])]
    return f[~f["kind"].isin(["unmatched", "class_total"]) & (f["parent_key"] != "")].copy()


def _values(s: pd.Series) -> str:
    return "; ".join(sorted({v for v in s if v}, key=float))


def table4(flagged: pd.DataFrame, water: str = "drinking") -> pd.DataFrame:
    f = _analysed(flagged, water)
    f["mx"] = pd.to_numeric(f["max_ugL"], errors="coerce")
    f["df"] = pd.to_numeric(f["detection_frequency"], errors="coerce")
    det = f[f["detection_0_1"] == "detected"]
    out = []
    for fam, g in det.groupby("parent_key"):
        top = g.dropna(subset=["mx"]).sort_values("mx", ascending=False)
        out.append({"family": fam, "census_state": g["census_state"].iloc[0],
                    "studies_detected": g["study_id"].nunique(), "rows_detected": len(g),
                    "rows_measured": int((f["parent_key"] == fam).sum()),
                    "states": "; ".join(sorted(set(g["state"]))),
                    "max_ugL": top["mx"].iloc[0] if len(top) else float("nan"),
                    "max_study": top["study_id"].iloc[0] if len(top) else "",
                    "df_min": g["df"].min(), "df_max": g["df"].max(),
                    "is10500_value": _values(g["is10500_value"]), "who_gv_value": _values(g["who_gv_value"])})
    t = pd.DataFrame(out)
    return t.sort_values(["studies_detected", "max_ugL", "family"], ascending=[False, False, True],
                         na_position="last").reset_index(drop=True)


def above_rows(flagged: pd.DataFrame) -> pd.DataFrame:
    f = flagged[(flagged["era"] != "before_2000") & (flagged["source_water"] == "False") &
                (flagged["is10500_flag"] == "above")]
    cols = ["row_id", "study_id", "state", "water_type", "sampling_start", "sampling_end", "analyte_reported",
            "parent_key", "census_state", "n_samples", "max_ugL", "is10500_value", "benchmark_0_1_flag", "who_gv_flag"]
    return f[cols].sort_values(["study_id", "row_id"]).reset_index(drop=True)


def main(root: Path = ROOT):
    lit = root / "outputs/lit"
    flagged = pd.read_csv(lit / "flagged_rows.csv", dtype=str, keep_default_na=False)
    table4(flagged, "drinking").to_csv(lit / "table4.csv", index=False)
    table4(flagged, "source").to_csv(lit / "table4_source.csv", index=False)
    a = above_rows(flagged)
    a.to_csv(lit / "above_rows.csv", index=False)
    print(f"table4: {len(table4(flagged))} drinking-water families detected; above_rows: {len(a)}")


if __name__ == "__main__":
    main()
