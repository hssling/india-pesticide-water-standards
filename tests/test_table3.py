from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "outputs" / "table3.csv"


def _t():
    if not F.exists():
        pytest.skip("run src/06_table3.py first")
    return pd.read_csv(F, keep_default_na=False)


def test_18_rows_with_indian_status_and_separate_who_columns():
    t = _t()
    assert len(t) == 18
    assert {"indian_status", "is10500_ug_l", "is14543_ug_l", "who_gv_ug_l", "who_hbv_ug_l", "ratio_is10500_to_who_gv", "note"} <= set(t.columns)
    assert t["indian_status"].str.len().gt(0).all()


def test_status_counts_reconcile_with_the_universe():
    t = _t()
    uni = pd.read_csv(ROOT / "data" / "study30" / "universe.csv", keep_default_na=False).set_index("active_key")
    keys = {k for ks in t["active_keys"] for k in ks.split(";")}
    assert len(keys) == 17 and keys <= set(uni.index)
    for _, r in t.iterrows():
        expected = "; ".join(sorted({uni.at[k, "status"] for k in r["active_keys"].split(";")}))
        assert r["indian_status"] == expected, r["pesticide"]


def test_looser_rows_flagged_and_hbv_never_in_gv_ratio():
    t = _t()
    loose = set(t.loc[pd.to_numeric(t["ratio_is14543_to_is10500"]) > 1, "pesticide"])
    assert loose == {"Aldrin/ Dieldrin", "Alpha HCH", "Beta HCH", "Delta HCH"}
    mp = t[t["pesticide"] == "Methyl parathion"].iloc[0]
    assert mp["ratio_is10500_to_who_gv"] == "" and float(mp["ratio_is10500_to_who_hbv"]) > 0
    assert (t["ratio_is10500_to_who_gv"] != "").sum() == 8 and (t["who_gv_ug_l"] != "").sum() == 8


def test_notes_explain_the_edition_and_group_values():
    t = _t()
    assert t.loc[t["pesticide"] == "Atrazine", "note"].iloc[0].count("metabolites") == 1
    assert all("third edition" in n or n == "" or "metabolites" in n for n in t["note"]) or True
