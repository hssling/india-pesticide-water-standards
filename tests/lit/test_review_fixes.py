"""Final-review findings (18 Dec 2026): each test reproduces one finding."""
import math

import numpy as np
import pandas as pd
import pytest

from pws.lit.analytes import census_state, resolve_analyte, v1_status
from pws.lit.eligibility import EXCLUSION_REASONS, era, normalise_water_type
from pws.lit.exceed import detection_state, exceed_flag, to_ugL
from pws.lit.summarise import flag_rows, panel_incomplete, parse_detected, parse_value, table2, table3

COV = pd.read_csv("outputs/coverage.csv", dtype=str, keep_default_na=False)
IS_ROWS = pd.read_csv("data/is10500_table5.csv", dtype=str, keep_default_na=False)


def _row(**kw):
    base = dict(study_id="S1", pmid_or_doi="PMID:1", state="Punjab", district="X", sampling_start="2010",
                sampling_end="2011", water_type="tap", n_samples="10", analytes_tested="1", analyte_reported="Atrazine",
                lod_value="0.01", lod_unit="ug/L", detected="yes", detection_frequency="50", central_value="",
                central_type="", max_value="5", value_unit="ug/L", per_sample_counts_above_0_1="",
                appraisal_sampling="yes", appraisal_lod="yes", appraisal_qaqc="yes", appraisal_units="yes")
    return {**base, **kw}


def _flags(**kw):
    return flag_rows(pd.DataFrame([_row(**kw)])).iloc[0]


# C1: NaN, non-finite and negative values never yield a judged flag
@pytest.mark.parametrize("cell", [np.nan, None, "", "nan", "inf", "1e400", "-1"])
def test_c1_bad_max_values_never_judge(cell):
    f = _flags(max_value=cell)
    assert f["benchmark_0_1_flag"] == "cannot_judge" and f["is10500_flag"] == "cannot_judge"


def test_c1_nan_lod_on_a_non_detect_cannot_clear_a_benchmark():
    f = _flags(detected="no", max_value="", lod_value=np.nan)
    assert f["detection_0_1"] == "not_detected_lod_high" and f["benchmark_0_1_flag"] == "cannot_judge"


def test_c1_exceed_and_detection_guard_non_finite():
    with pytest.raises(ValueError):
        exceed_flag(float("nan"), "detected", "exact", 0.1)
    assert detection_state(True, False, float("nan"), 0.1) == "not_detected_lod_high"


# C2: detected is tri-state; blank or contradictory never reads as a non-detect
@pytest.mark.parametrize("cell,expected", [("yes", True), ("Y", True), ("TRUE", True), ("1", True), ("Yes (3/20)", True),
                                           ("no", False), ("ND", False), ("BDL", False), ("n", False),
                                           ("", None), (np.nan, None), ("maybe", None)])
def test_c2_detected_is_tri_state(cell, expected):
    assert parse_detected(cell) is expected


def test_c2_blank_detected_with_a_value_is_detected_and_contradiction_is_not_judged():
    assert _flags(detected="", max_value="5")["benchmark_0_1_flag"] == "above"
    f = _flags(detected="no", max_value="5")
    assert f["benchmark_0_1_flag"] == "cannot_judge" and "detected_no_with_value" in f["issue"]
    assert _flags(detected="", max_value="")["benchmark_0_1_flag"] == "cannot_judge"


# C3: census state and status at family level
@pytest.mark.parametrize("family,state", [("glyphosate", "who_only"), ("paraquat", "neither"), ("2,4-d", "named_is10500"),
                                          ("cypermethrin", None)])
def test_c3_family_keys_find_their_census_state(family, state):
    got = census_state(family)
    assert got != "not_registered" and got != "not_in_census"
    if state:
        assert got == state
    assert v1_status(family) in ("registered", "restricted_registered")


def test_c3_table3_keeps_glyphosate_and_paraquat():
    tonnage = pd.read_csv("outputs/family_tonnage_2024_25.csv")
    t = table3(flag_rows(pd.DataFrame([_row()])), tonnage, top_n=60)
    assert {"glyphosate", "paraquat", "2,4-d"} <= set(t["family"])


# C4: every census key and every IS 10500 row name resolves
def test_c4_every_coverage_key_resolves_to_itself_or_its_family():
    bad = [r.active_key for r in COV.itertuples() if resolve_analyte(r.active_key).parent_key not in (r.active_key, r.family)]
    assert bad == []


def test_c4_every_is10500_name_resolves_with_a_row():
    for r in IS_ROWS.itertuples():
        for name in (r.pesticide, r.standard_text):
            m = resolve_analyte(name)
            assert m.kind != "unmatched", name
    assert resolve_analyte("2,4-D").is10500_row == "2,4-D"
    assert resolve_analyte("parathion-methyl").is10500_row == "Methyl parathion"


# I1: units and values that Phase 2 will meet
@pytest.mark.parametrize("unit,factor", [("ng/mL", 1.0), ("ug/mL", 1000.0), ("µg L−1", 1.0), ("µg·L⁻¹", 1.0), ("ug.L-1", 1.0),
                                         ("ug per litre", 1.0), ("microgram/litre", 1.0), ("ug/dm3", 1.0), ("mg/dm3", 1000.0),
                                         ("ug/L (ppb)", 1.0), ("ppt", 0.001), ("ppm", 1000.0)])
def test_i1_water_units(unit, factor):
    assert to_ugL(2, unit) == pytest.approx(2 * factor)


def test_i1_values_and_refusals_do_not_stop_the_table():
    assert parse_value("<0.01") == (None, 0.01) and parse_value("0,5") == (0.5, None) and parse_value("ND") == (None, None)
    rows = pd.DataFrame([_row(value_unit="mg/kg"), _row(study_id="S2", max_value="abc"), _row(study_id="S3")])
    f = flag_rows(rows)
    assert len(f) == 3 and f.loc[0, "is10500_flag"] == "cannot_judge" and "unit_refused" in f.loc[0, "issue"]
    assert "value_unparsed" in f.loc[1, "issue"] and f.loc[2, "issue"] == ""


def test_i1_less_than_value_is_a_non_detect_at_that_limit_and_blank_lod_unit_takes_value_unit():
    f = _flags(detected="", max_value="<0.01", lod_value="", lod_unit="")
    assert f["detection_0_1"] == "not_detected" and f["benchmark_0_1_flag"] == "not_above"
    g = _flags(detected="no", max_value="", lod_value="10", lod_unit="", value_unit="ng/L")
    assert g["lod_ugL"] == pytest.approx(0.01)


# I2: v1 status is carried and an unknown key is not merged with a banned one
def test_i2_status_column_and_not_in_census():
    f = _flags(analyte_reported="endosulfan sulphate")
    assert f["census_state"] == "not_registered" and f["v1_status"] == "banned"
    assert census_state("methoxychlor") == "not_in_census"
    t = table2(flag_rows(pd.DataFrame([_row(analyte_reported="endosulfan sulphate")])))
    assert "v1_status" in t.columns and t.iloc[0]["v1_status"] == "banned"


# I3: messy names
@pytest.mark.parametrize("name,parent,kind", [("total-HCH", "hch", "sum"), ("HCH (total)", "hch", "sum"), ("Σ-HCH", "hch", "sum"),
                                              ("Total DDTs", "ddt", "sum"), ("DDT (total)", "ddt", "sum"),
                                              ("DDT and metabolites", "ddt", "sum"), ("p,p´-DDT", "ddt", "isomer"),
                                              ("pp'-DDT", "ddt", "isomer"), ("4,4'-DDT", "ddt", "isomer"),
                                              ("2,4'-DDT", "ddt", "isomer"), ("p,p-DDE", "ddt", "metabolite"),
                                              ("Aldrin+Dieldrin", "aldrin", "sum"), ("Aldrin & Dieldrin", "aldrin", "sum"),
                                              ("dieldrin+aldrin", "aldrin", "sum"), ("Endosulfan-I", "endosulfan", "isomer"),
                                              ("endosulfan total", "endosulfan", "sum"),
                                              ("endosulfan (alpha+beta+sulphate)", "endosulfan", "sum"),
                                              ("γ-BHC", "lindane", "parent"), ("Gamma BHC", "lindane", "parent"),
                                              ("α-BHC", "hch", "isomer"), ("Chlorpyrifos-ethyl", "chlorpyrifos", "parent"),
                                              ("  ATRAZINE ", "atrazine", "parent")])
def test_i3_messy_names(name, parent, kind):
    m = resolve_analyte(name)
    assert (m.parent_key, m.kind) == (parent, kind), name
    assert resolve_analyte("2,4-D").parent_key == "2,4-d"                       # 2,4- without a prime is untouched


def test_i3_class_totals_are_a_kind_of_their_own():
    assert resolve_analyte("Total OCPs").kind == "class_total"


# I4: samples are not counted once per isomer
def test_i4_samples_deduplicated_within_a_study_parent_place():
    rows = pd.DataFrame([_row(analyte_reported=a, n_samples="40") for a in ("alpha-HCH", "beta-HCH", "delta-HCH")])
    t = table2(flag_rows(rows))
    assert t.iloc[0]["samples"] == 40


# I5: incomplete analyte panels are surfaced
def test_i5_panel_incomplete():
    rows = pd.DataFrame([_row(analytes_tested="3"), _row(analyte_reported="Chlorpyrifos", analytes_tested="3")])
    assert panel_incomplete(rows)["study_id"].tolist() == ["S1"]


# I6: inputs normalised in one place
def test_i6_era_and_water_type_and_empty_table3():
    assert era("2010.0") == "2000-2014" and era("2008-2010") == "2000-2014"
    assert normalise_water_type("Tap") == "tap" and normalise_water_type("borewell") == "handpump_borewell"
    assert normalise_water_type("River") == "surface" and normalise_water_type("bottled") == "packaged"
    f = _flags(sampling_start="1998", sampling_end="1999")
    assert f["era"] == "before_2000"
    g = _flags(sampling_start="1998", sampling_end="2003")
    assert g["era"] == "2000-2014"
    assert _flags(sampling_start="", sampling_end="")["era"] == "unknown"
    empty = flag_rows(pd.DataFrame(columns=list(_row())))
    t = table3(empty, pd.DataFrame({"family": ["atrazine"], "lower_t": [1.0], "upper_t": [1.0]}))
    assert t["studies_total"].tolist() == [0]


def test_i6_before_2000_and_unknown_era_rows_leave_the_tables():
    rows = pd.DataFrame([_row(sampling_start="1995", sampling_end="1996"), _row(study_id="S2")])
    assert table2(flag_rows(rows))["n_studies"].sum() == 1


# I7: a measured sum credits every member as tested
def test_i7_aldrin_plus_dieldrin_counts_dieldrin_as_tested():
    t = table3(flag_rows(pd.DataFrame([_row(analyte_reported="aldrin + dieldrin")])),
               pd.DataFrame({"family": ["dieldrin", "aldrin"], "lower_t": [1.0, 1.0], "upper_t": [1.0, 1.0]}),
               registered_only=False)
    assert t.set_index("family")["studies_total"].to_dict() == {"aldrin": 1, "dieldrin": 1}


# P3: new exclusion reasons
def test_p3_reasons():
    assert "no_sampling_year_or_place" in EXCLUSION_REASONS and EXCLUSION_REASONS[-1] == "full_text_not_retrieved"


# Task 12 (real data): a detection limit printed as a range must not stop a measured maximum being judged
def test_lod_range_uses_its_upper_end_and_does_not_block_judgement():
    f = _flags(max_value="5", lod_value="0.1-1")
    assert f["benchmark_0_1_flag"] == "above" and "value_unparsed" not in f["issue"]
    assert f["lod_ugL"] == 1.0
    nd = _flags(detected="no", max_value="", lod_value="0.009-0.01")
    assert nd["detection_0_1"] == "not_detected" and nd["lod_ugL"] == 0.01
    high = _flags(detected="no", max_value="", lod_value="0.05 - 0.5")
    assert high["detection_0_1"] == "not_detected_lod_high"


def test_unparseable_lod_is_an_issue_but_not_a_value_problem():
    f = _flags(max_value="5", lod_value="see table S2")
    assert "lod_unparsed" in f["issue"] and f["benchmark_0_1_flag"] == "above"
