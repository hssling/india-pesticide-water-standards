from pathlib import Path

import pandas as pd

from pws.census import food_uses
from pws.compare import limits
from pws.coverage import coverage
from pws.indian import annex_d, is10500
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
SYN = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
CENSUS = pd.read_csv(D / "study24" / "census_pairs.csv")


def _lim():
    return limits(is10500(), annex_d(), entries(), SYN).set_index("pesticide")


def test_packaged_water_is_looser_for_four_rows_and_tighter_for_chlorpyrifos():
    t = _lim()
    for p in ("Alpha HCH", "Beta HCH", "Delta HCH", "Aldrin/ Dieldrin"):
        assert t.loc[p, "ratio_is14543_to_is10500"] > 1, p
    assert round(t.loc["Alpha HCH", "ratio_is14543_to_is10500"], 1) == 10.0
    assert round(t.loc["Chlorpyrifos", "ratio_is14543_to_is10500"], 4) == round(0.1 / 30, 4)
    assert t.loc["DDT", "ratio_is14543_to_is10500"] < 1


def test_atrazine_who_value_is_for_the_group_and_differs_from_is_10500():
    r = _lim().loc["Atrazine"]
    assert r["is10500_ug_l"] == 2 and r["who_gv_ug_l"] == 100 and pd.isna(r["who_hbv_ug_l"])
    assert round(r["ratio_is10500_to_who_gv"], 2) == 0.02 and "metabolites" in r["note"]


def test_health_based_values_are_marked_as_such():
    t = _lim()
    assert t.loc["Methyl parathion", "who_hbv_ug_l"] == 9 and pd.isna(t.loc["Methyl parathion", "who_gv_ug_l"])
    assert t.loc["Endosulfan", "who_hbv_ug_l"] == 20 and t.loc["Malathion", "who_hbv_ug_l"] == 900
    assert pd.isna(t.loc["Methyl parathion", "ratio_is10500_to_who_gv"])          # health-based values never enter the guideline-value ratio
    assert round(t.loc["Methyl parathion", "ratio_is10500_to_who_hbv"], 4) == round(0.3 / 9, 4)
    for p in ("Monocrotophos", "Butachlor"):
        assert pd.isna(t.loc[p, "who_gv_ug_l"]) and pd.isna(t.loc[p, "who_hbv_ug_l"])


def test_eight_rows_have_a_who_guideline_value():
    t = _lim()
    assert t["who_gv_ug_l"].notna().sum() == 8


def test_food_uses_distinguishes_not_in_census_from_zero_pairs():
    a = food_uses("glyphosate-ammonium", CENSUS, SYN)
    assert a["in_census"] and a["n_pairs"] > 0
    b = food_uses("no-such-active", CENSUS, SYN)
    assert b["in_census"] is False and b["n_pairs"] == 0
    non_food = CENSUS[CENSUS["category"].isna()]["pesticide_key"].value_counts()
    only_non_food = [k for k in non_food.index if k not in set(CENSUS.loc[CENSUS["category"].notna(), "pesticide_key"])]
    if only_non_food:
        r = food_uses(only_non_food[0], CENSUS, SYN)
        assert r["in_census"] is True and r["n_pairs"] == 0 and r["n_crops"] == 0
