"""Phase 2 Task 13: PRISMA counts, Tables 1-3, State context and the headline numbers."""
import importlib.util
import json
import shutil
from pathlib import Path

import pandas as pd

from pws.lit.eligibility import EXCLUSION_REASONS
from pws.lit.prisma import counts

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "tests" / "lit" / "fixtures" / "extraction_phase2.csv"


def runner():
    spec = importlib.util.spec_from_file_location("an22", ROOT / "src" / "22_analysis.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def inputs():
    rows = pd.read_csv(FIX, dtype=str, keep_default_na=False)
    records = pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "pmid:4", "pmid:5", "pmid:6", "report:a", "pmid:7"],
                            "origin": ["search"] * 6 + ["report", "chase"],
                            "sources": ["pubmed;europepmc", "pubmed", "europepmc", "pubmed", "europepmc", "pubmed", "", ""],
                            "language": ["eng", "eng", "eng", "eng", "hin", "eng", "", "eng"]})
    ta = pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "pmid:4", "pmid:5", "pmid:6", "pmid:7"],
                       "set": ["search"] * 6 + ["chase"],
                       "reason1": ["", "", "", "not_india", "not_english", "review", ""],
                       "reason2": ["", "", "", "not_india", "not_english", "review", ""],
                       "route": ["full_text"] * 3 + ["exclude", "exclude", "chase", "full_text"]})
    retractions = pd.DataFrame({"key": ["pmid:1"], "verdict": ["not_retracted"], "checked_on": ["2026-12-18"]})
    status = pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "pmid:7", "report:a"],
                           "source": ["pmc", "pmc", "epmc_oa", "not_obtained", "agency_pdf"],
                           "chars": ["900", "900", "900", "0", "400"]})
    dec = pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "pmid:7", "report:a"],
                        "set": ["search", "search", "search", "chase", "search"],
                        "final_decision": ["include", "include", "include", "exclude", "exclude"],
                        "final_reason": ["", "", "", "full_text_not_retrieved", "no_quantitative_result"]})
    reports = pd.DataFrame({"key": ["report:a"], "decision": ["full_text"]})
    return rows, records, ta, retractions, status, dec, reports


def test_prisma_order():
    rows, records, ta, retractions, status, dec, reports = inputs()
    p = counts(records, ta, retractions, status, dec, reports, rows=rows)
    stages = p["stage"].tolist()
    assert stages[0] == "identified_pubmed" and stages[-1] == "included_rows"
    ft = [s for s in stages if s.startswith("excluded_ft_")]
    assert ft == [f"excluded_ft_{c}" for c in EXCLUSION_REASONS]
    n = p.set_index("stage")["n"]
    assert n["included_studies"] == 3 and n["included_rows"] == 14 and n["excluded_ta_not_india"] == 1
    assert n["excluded_ft_no_quantitative_result"] == 1 and n["not_retrieved"] == 1


def setup(tmp):
    rows, records, ta, retractions, status, dec, reports = inputs()
    for d in ("data/lit/extraction", "data/lit/search", "data/lit/screening", "data/lit/fulltext", "outputs/lit"):
        (tmp / d).mkdir(parents=True, exist_ok=True)
    rows.to_csv(tmp / "data/lit/extraction/rows.csv", index=False)
    dec.to_csv(tmp / "data/lit/extraction/ft_decisions.csv", index=False)
    records.to_csv(tmp / "data/lit/search/records.csv", index=False)
    reports.to_csv(tmp / "data/lit/search/agency_reports.csv", index=False)
    ta.to_csv(tmp / "data/lit/screening/ta_routes.csv", index=False)
    retractions.to_csv(tmp / "data/lit/retractions.csv", index=False)
    status.to_csv(tmp / "data/lit/fulltext/status.csv", index=False)
    pd.DataFrame(columns=["study_id", "key", "sampling_start", "sampling_end"]).to_csv(
        tmp / "outputs/lit/before_2000.csv", index=False)
    for name in ("table1.csv", "family_tonnage_2024_25.csv"):
        shutil.copy(ROOT / "outputs" / name, tmp / "outputs" / name)
    runner().main([], root=tmp)
    return json.loads((tmp / "outputs/lit/headline.json").read_text(encoding="utf-8"))


def test_source_rows_kept_apart(tmp_path):
    h = setup(tmp_path)
    assert sum(h["source_flags"]["benchmark_0_1"].values()) == 4          # the four surface rows
    assert sum(h["drinking_flags"]["benchmark_0_1"].values()) == 10
    assert h["source_flags"]["benchmark_0_1"]["above"] >= 1


def test_headline_from_tables(tmp_path):
    h = setup(tmp_path)
    rows = pd.read_csv(FIX, dtype=str)
    assert h["n_rows"] == len(rows) and h["n_studies"] == 3 and h["n_states_with_study"] == 3
    flagged = pd.read_csv(tmp_path / "outputs/lit/flagged_rows.csv", dtype=str, keep_default_na=False)
    drinking = flagged[(flagged["source_water"] == "False") & (flagged["detection_0_1"] == "detected")]
    assert sum(h["drinking_detected_rows_by_census_state"].values()) == len(drinking)
    assert set(h) >= {"top30_never_tested", "top30_never_tested_2015_on", "studies_testing_named_vs_top30",
                      "n_before_2000", "n_panel_incomplete_after_verification", "families_detected_by_census_state"}


def test_unmatched_listed(tmp_path):
    setup(tmp_path)
    un = pd.read_csv(tmp_path / "outputs/lit/unmatched_analytes.csv", dtype=str)
    assert {"xyzcide", "total OCPs"} <= set(un["analyte_reported"])


def test_context_36_units(tmp_path):
    setup(tmp_path)
    ctx = pd.read_csv(tmp_path / "outputs/lit/context_states.csv", dtype=str, keep_default_na=False).set_index("state")
    assert len(ctx) == 36 and ctx.loc["Sikkim", "dppqs_note"] == "Organic State" and ctx.loc["Sikkim", "t_2024_25"] == ""
    assert ctx.loc["Punjab", "studies"] == "1" and "doubtful" in ctx.loc["Jammu & Kashmir", "dppqs_note"]


def test_table1_condensed(tmp_path):
    setup(tmp_path)
    t1 = pd.read_csv(tmp_path / "outputs/lit/table1.csv", dtype=str)
    assert set(t1["regime"]) == {"is10500", "who", "overlap"}


def test_text_that_is_not_the_paper_counts_as_not_retrieved():
    """Task 16: a retrieved text the readers find is not the paper (a correction notice) is not retrieved, never
    assessed: sought = not_retrieved + assessed, and assessed = included + listed full-text exclusions."""
    rows, records, ta, retractions, status, dec, reports = inputs()
    status.loc[status["key"] == "pmid:3", "chars"] = "900"
    dec.loc[dec["key"] == "pmid:3", ["final_decision", "final_reason"]] = ["exclude", "full_text_not_retrieved"]
    n = counts(records, ta, retractions, status, dec, reports, rows=rows).set_index("stage")["n"]
    assert n["not_retrieved"] == 2 and n["assessed"] == 3
    listed = sum(n[f"excluded_ft_{c}"] for c in EXCLUSION_REASONS if c != "full_text_not_retrieved")
    assert n["sought_full_text"] == n["not_retrieved"] + n["assessed"]
    assert n["assessed"] == n["included_studies"] + listed
