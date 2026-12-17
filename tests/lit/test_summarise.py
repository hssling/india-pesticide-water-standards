from pathlib import Path

import pandas as pd

from pws.lit.summarise import flag_rows, table2, table3

FIX = Path(__file__).parent / "fixtures" / "extraction_small.csv"


def _rows():
    return pd.read_csv(FIX, dtype=str, keep_default_na=False)


def test_flags_follow_the_rules():
    f = flag_rows(_rows()).set_index(["study_id", "analyte_reported"])
    assert f.loc[("S1", "p,p'-DDE"), "is10500_flag"] == "above"            # component 2.5 > DDT 1 ug/L
    assert f.loc[("S1", "total HCH"), "is10500_flag"] == "cannot_judge"    # no IS row for the HCH sum
    assert f.loc[("S1", "total HCH"), "benchmark_0_1_flag"] == "cannot_judge"   # a sum above 0.1 proves nothing per member
    assert f.loc[("S1", "Chlorpyriphos"), "detection_0_1"] == "not_detected_lod_high"
    assert f.loc[("S3", "Chlorpyrifos"), "max_ugL"] == 0.08
    assert f.loc[("S3", "Chlorpyrifos"), "benchmark_0_1_flag"] == "not_above"
    assert f.loc[("S2", "Chlorpyrifos"), "source_water"] == True


def test_table2_keeps_water_types_apart_and_never_averages_central_values():
    t = table2(flag_rows(_rows()))
    chl = t[t.parent_key == "chlorpyrifos"]
    assert set(chl.water_type) == {"handpump_borewell", "surface", "tap"}
    surf = chl.set_index("water_type").loc["surface"]
    assert surf.n_studies == 1 and surf.benchmark_0_1_above == 1 and surf.per_sample_above_0_1 == 2
    tap = chl.set_index("water_type").loc["tap"]
    assert pd.isna(tap.per_sample_above_0_1)                               # not reported is NaN, never 0
    assert not [c for c in t.columns if "central_value" in c or c.startswith("mean")]
    assert "central_types" in t.columns


def test_table3_shows_zero_for_a_top_active_never_tested():
    tonnage = pd.DataFrame({"family": ["mancozeb", "chlorpyrifos", "atrazine"], "lower_t": [900.0, 500.0, 100.0],
                            "upper_t": [950.0, 600.0, 120.0]})
    t = table3(flag_rows(_rows()), tonnage, top_n=3).set_index("family")
    assert t.loc["mancozeb", "studies_total"] == 0 and t.loc["mancozeb", "studies_2015-"] == 0
    assert t.loc["chlorpyrifos", "studies_2000-2014"] == 1 and t.loc["chlorpyrifos", "studies_2015-"] == 2
    assert t.loc["atrazine", "studies_total"] == 1
    assert list(t["rank"]) == [1, 2, 3]
