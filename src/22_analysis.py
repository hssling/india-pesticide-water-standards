"""Phase 2, step 22: Tables 1-3, the State context, appraisal, unmatched analytes, PRISMA and the headline numbers
(study 32, plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/22_analysis.py

Reads the included studies' rows (data/lit/extraction/rows.csv, keys with final_decision = include in ft_decisions.csv),
flags every row against the three benchmarks (`pws.lit.summarise.flag_rows`; written to outputs/lit/flagged_rows.csv, values
only) and writes, in outputs/lit/:
  table1.csv            the v1 census summary (v1 outputs/table1.csv, condensed: IS 10500, WHO and their overlap; the
                        Annex D and FSSAI rows repeat the IS 10500 counts and are left out)
  table2.csv            measured pesticides by census state and water type (`summarise.table2`)
  table3.csv            the top 30 registered families by 2024-25 tonnage against the studies that tested them
                        (`summarise.table3`); table3_note.txt names the unregistered families left out
  context_states.csv    36 States/UTs: studies, studies with a detection, detected rows, NFHS-5 water columns, DPPQS
                        2024-25 tonnage and their ranks; DPPQS NR / Organic State kept as notes, never zero
  appraisal.csv         one line per study, the four appraisal fields
  unmatched_analytes.csv rows the census could not place (unmatched, class totals) and every row with an issue
  prisma.csv            `pws.lit.prisma.counts`
  headline.json         every number the text quotes, computed from the tables above
Drinking water is tap, handpump/borewell, dug well and packaged; source water (other groundwater, surface) is always
counted apart.
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.analytes import family_of  # noqa: E402
from pws.lit.context import CANONICAL_UNITS, load_dppqs_state, load_nfhs5_water, state_ranks  # noqa: E402
from pws.lit.prisma import counts  # noqa: E402
from pws.lit.studies import study_table  # noqa: E402
from pws.lit.summarise import ERAS, BENCHMARKS, FLAGS, flag_rows, panel_incomplete, table2, table3  # noqa: E402

TABLE1_REGIMES = ("is10500", "who", "overlap")
APPRAISAL = ["appraisal_sampling", "appraisal_lod", "appraisal_qaqc", "appraisal_units"]
JK_FLAG = "2024-25 value (8,390 t) doubtful: about 10x neighbouring years; ranks shown, value not used in text"
NFHS_COLS = ["groundwater_main_source_pct", "no_treatment_pct"]


def _csv(path, **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, **kw) if Path(path).exists() else pd.DataFrame()


def _families(flagged, mask=None):
    f = flagged if mask is None else flagged[mask]
    keys = f["tested_keys"].str.split(";").explode()
    return {family_of(k) for k in keys if isinstance(k, str) and k}


def _flag_counts(f):
    return {b: {flag: int((f[f"{b}_flag"] == flag).sum()) for flag in FLAGS} for b in BENCHMARKS}


def context_table(rows, flagged, table):
    states = table.assign(state=table["states"].str.split(";")).explode("state")
    studies = states.groupby("state")["study_id"].nunique()
    detected_rows = flagged[flagged["detection_0_1"] == "detected"]
    from pws.lit.ft import state_of
    det_state = detected_rows["state"].map(state_of)
    det_studies = detected_rows.assign(_s=det_state).groupby("_s")["study_id"].nunique()
    out = pd.DataFrame({"state": list(CANONICAL_UNITS)})
    out["studies"] = out["state"].map(studies).fillna(0).astype(int)
    out["studies_with_detection"] = out["state"].map(det_studies).fillna(0).astype(int)
    out["detected_rows"] = out["state"].map(det_state.value_counts()).fillna(0).astype(int)
    nfhs = load_nfhs5_water()[["state", *NFHS_COLS]]
    dppqs = load_dppqs_state()[["state", "t_2024_25", "note_2024_25"]].rename(columns={"note_2024_25": "dppqs_note"})
    out = out.merge(nfhs, on="state", how="left").merge(dppqs, on="state", how="left")
    out.loc[out["state"] == "Jammu & Kashmir", "dppqs_note"] = JK_FLAG
    out = state_ranks(out, [*NFHS_COLS, "t_2024_25"])
    return out


def main(argv=None, root=ROOT):
    root = Path(root)
    lit = root / "outputs" / "lit"
    lit.mkdir(parents=True, exist_ok=True)
    decisions = _csv(root / "data/lit/extraction/ft_decisions.csv")
    included = set(decisions.loc[decisions["final_decision"] == "include", "key"])
    rows = _csv(root / "data/lit/extraction/rows.csv")
    rows = rows[rows["key"].isin(included)].reset_index(drop=True)
    records = _csv(root / "data/lit/search/records.csv")
    flagged = flag_rows(rows)
    flagged.to_csv(lit / "flagged_rows.csv", index=False)

    t1 = _csv(root / "outputs/table1.csv")
    t1[t1["regime"].isin(TABLE1_REGIMES)].to_csv(lit / "table1.csv", index=False)
    t2 = table2(flagged)
    t2.to_csv(lit / "table2.csv", index=False)
    tonnage = pd.read_csv(root / "outputs/family_tonnage_2024_25.csv")
    t3 = table3(flagged, tonnage)
    t3.to_csv(lit / "table3.csv", index=False)
    everything = table3(flagged, tonnage, top_n=len(tonnage), registered_only=False)
    cut = t3["lower_t"].min() if len(t3) else float("inf")
    left_out = everything[~everything["family"].isin(t3["family"]) & (everything["lower_t"] >= cut)]
    (lit / "table3_note.txt").write_text(
        "Left out of Table 3 (not registered, not classified or not in the census) although their 2024-25 tonnage "
        f"would rank within the top 30: {'; '.join(f'{f} ({s})' for f, s in zip(left_out['family'], left_out['census_state'])) or 'none'}.\n",
        encoding="utf-8")

    table = study_table(rows, records if len(records) else pd.DataFrame(columns=["key", "year", "authors"]))
    context = context_table(rows, flagged, table)
    context.to_csv(lit / "context_states.csv", index=False)
    rows.groupby("study_id")[APPRAISAL].first().reset_index().to_csv(lit / "appraisal.csv", index=False)
    unmatched = flagged[flagged["kind"].isin(["unmatched", "class_total"]) | (flagged["issue"].fillna("") != "")]
    unmatched[["row_id", "study_id", "state", "water_type", "analyte_reported", "kind", "issue"]].to_csv(
        lit / "unmatched_analytes.csv", index=False)

    prisma = counts(records, _csv(root / "data/lit/screening/ta_routes.csv"), _csv(root / "data/lit/retractions.csv"),
                    _csv(root / "data/lit/fulltext/status.csv"), decisions, _csv(root / "data/lit/search/agency_reports.csv"),
                    rows=rows, log=_csv(root / "outputs/lit/search_log.csv") if (lit / "search_log.csv").exists() else None)
    prisma.to_csv(lit / "prisma.csv", index=False)

    every_row = flagged
    flagged = flagged[flagged["era"].isin(ERAS)]   # final review I4: rows sampled before 2000 are supplement only
    source = flagged["source_water"] == True   # noqa: E712  (bool column; unknown water type is None)
    drinking = flagged["source_water"] == False   # noqa: E712
    detected = flagged["detection_0_1"] == "detected"
    by_state = lambda m: {k: int(v) for k, v in flagged[m]["census_state"].value_counts().sort_index().items()}  # noqa: E731
    top30 = set(t3["family"])
    tested_by_study = flagged.assign(_k=flagged["tested_keys"].str.split(";")).explode("_k")
    tested_by_study = tested_by_study[tested_by_study["_k"].fillna("") != ""]
    tested_by_study["_family"] = tested_by_study["_k"].map(family_of)
    named = tested_by_study[tested_by_study["census_state"] == "named_is10500"]["study_id"].nunique()
    top_unnamed = tested_by_study[tested_by_study["_family"].isin(top30) &
                                  (tested_by_study["census_state"] != "named_is10500")]["study_id"].nunique()
    fam_detected = {}
    for state, g in flagged[detected].groupby("census_state"):
        fam_detected[state] = len(_families(g))
    before = _csv(lit / "before_2000.csv")
    headline = {
        "n_studies": int(rows["study_id"].nunique()), "n_rows": int(len(rows)),
        "n_rows_analysed": int(len(flagged)), "n_rows_before_2000": int((every_row["era"] == "before_2000").sum()),
        "n_rows_era_unknown": int((every_row["era"] == "unknown").sum()),
        "n_states_with_study": int((context["studies"] > 0).sum()),
        "n_families_measured": len(_families(flagged)), "n_families_detected": len(_families(flagged, detected)),
        "families_detected_by_census_state": dict(sorted(fam_detected.items())),
        "drinking_detected_rows_by_census_state": by_state(drinking & detected),
        "source_detected_rows_by_census_state": by_state(source & detected),
        "drinking_flags": _flag_counts(flagged[drinking]), "source_flags": _flag_counts(flagged[source]),
        "top30_never_tested": int((t3["studies_total"] == 0).sum()),
        "top30_never_tested_2015_on": int((t3["studies_2015-"] == 0).sum()),
        "studies_testing_named_vs_top30": {"named_is10500": int(named), "top30_without_named_limit": int(top_unnamed)},
        "n_before_2000": int(len(before)),
        "n_panel_incomplete_after_verification": int(len(panel_incomplete(rows))) if len(rows) else 0,
    }
    (lit / "headline.json").write_text(json.dumps(headline, indent=2), encoding="utf-8")
    print(f"{headline['n_studies']} studies, {headline['n_rows']} rows; tables and headline.json in {lit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
