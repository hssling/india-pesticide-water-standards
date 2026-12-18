"""Study 32 Phase 3 review fix: per-family concentrations and the list of rows above IS 10500."""
import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("conc", ROOT / "src/28_concentrations.py")
conc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conc)


def _row(**kw):
    base = dict(row_id="r", study_id="s1", state="Delhi", water_type="tap", analyte_reported="x", parent_key="ddt",
                kind="parent", census_state="named_is10500", source_water="False", era="2015-", max_ugL="",
                detection_0_1="detected", detection_frequency="", is10500_value="1.0", who_gv_value="1.0",
                is10500_flag="cannot_judge", benchmark_0_1_flag="cannot_judge", who_gv_flag="cannot_judge",
                n_samples="", sampling_start="2016", sampling_end="2016")
    base.update(kw)
    return base


def frame(*rows):
    return pd.DataFrame([_row(**r) for r in rows]).astype(str)


def test_table4_takes_highest_maximum_and_counts_studies():
    f = frame(dict(row_id="a", max_ugL="0.5", detection_frequency="20"),
              dict(row_id="b", study_id="s2", state="Gujarat", max_ugL="2.0", detection_frequency="60"),
              dict(row_id="c", study_id="s2", detection_0_1="not_detected"))
    t = conc.table4(f, water="drinking").set_index("family")
    assert t.loc["ddt", "studies_detected"] == 2 and t.loc["ddt", "rows_detected"] == 2 and t.loc["ddt", "rows_measured"] == 3
    assert t.loc["ddt", "max_ugL"] == 2.0 and t.loc["ddt", "max_study"] == "s2"
    assert (t.loc["ddt", "df_min"], t.loc["ddt", "df_max"]) == (20.0, 60.0)


def test_table4_keeps_water_types_apart_and_drops_unmatched_and_early_rows():
    f = frame(dict(row_id="a", max_ugL="5"), dict(row_id="b", source_water="True", max_ugL="9"),
              dict(row_id="c", parent_key="unmatched:hcb", kind="unmatched", max_ugL="3"),
              dict(row_id="d", era="before_2000", max_ugL="99"))
    t = conc.table4(f, water="drinking")
    assert list(t["family"]) == ["ddt"] and t["max_ugL"].iloc[0] == 5.0
    assert conc.table4(f, water="source")["max_ugL"].iloc[0] == 9.0


def test_family_detected_without_any_maximum_has_blank_maximum():
    t = conc.table4(frame(dict(row_id="a")), water="drinking")
    assert pd.isna(t["max_ugL"].iloc[0]) and t["max_study"].iloc[0] == ""


def test_above_rows_lists_only_drinking_rows_above_is10500():
    f = frame(dict(row_id="a", is10500_flag="above", max_ugL="3"), dict(row_id="b", is10500_flag="not_above"),
              dict(row_id="c", source_water="True", is10500_flag="above"))
    a = conc.above_rows(f)
    assert list(a["row_id"]) == ["a"] and {"max_ugL", "is10500_value", "study_id", "sampling_start"} <= set(a.columns)
