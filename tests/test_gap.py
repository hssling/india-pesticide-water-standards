from pathlib import Path

import pandas as pd
import pytest

from pws.gap import family_tonnage, gap_list

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SYN = pd.read_csv(ROOT / "data" / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
CENSUS = pd.read_csv(ROOT / "data" / "study24" / "census_pairs.csv")


def _needs_run():
    if not (OUT / "coverage.csv").exists():
        pytest.skip("run src/03_coverage.py first")


def _inputs():
    _needs_run()
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    cls = pd.read_csv(ROOT / "data" / "study30" / "classification.csv", keep_default_na=False)
    ton = pd.read_csv(OUT / "family_tonnage_2024_25.csv")
    return cov, cls, ton


def test_family_tonnage_counts_a_family_once_across_its_salts_and_mixtures():
    import openpyxl
    from pws.dppqs import read_table
    tmp = ROOT / "outputs" / "_t.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in ([None] * 3, ["x"], ["u"], ["S. No.", "Pesticides", "Group", "2024-25"], [None, "CHEMICAL PESTICIDES"], [1, "Alpha", "i", 10],
              [2, "Alpha Salt", "i", 3], [3, "Alpha + Beta", "i", 5], [4, "Beta", "i", 7], [None, "Total Chemical pesticides", None, 25]):
        ws.append(r)
    wb.save(tmp)
    syn = pd.DataFrame([("Alpha", "alpha", "alpha", "active", ""), ("Alpha Salt", "alpha-salt", "alpha", "active", ""),
                        ("Beta", "beta", "beta", "active", "")], columns=["name_raw", "iso_name", "parent_for_mrl", "kind", "source"])
    t = family_tonnage(read_table(tmp), syn, pd.DataFrame(columns=["name_raw", "active_key", "reason"]), pd.DataFrame(columns=["name", "active_key", "reason"]),
                       pd.DataFrame(columns=["active_key", "via_key", "reason"]), "2024-25").set_index("family")
    tmp.unlink()
    assert (t.loc["alpha", "lower_t"], t.loc["alpha", "upper_t"]) == (13, 18) and (t.loc["beta", "lower_t"], t.loc["beta", "upper_t"]) == (7, 12)


def test_membership_rule():
    cov, cls, ton = _inputs()
    g = gap_list(cov, ton, cls, CENSUS, SYN)
    reg = cov[(cov["on_registered"].astype(str) == "True") & (cov["kind"] != "biological")]
    expect = set(reg.loc[(reg["is10500"] != "named_limit") & (reg["who"] == "not_covered"), "family"])
    assert set(g["family"]) == expect and g["family"].is_unique
    assert not set(g["family"]) & set(reg.loc[reg["is10500"] == "named_limit", "family"])
    assert not set(g["family"]) & set(reg.loc[reg["who"] != "not_covered", "family"])


def test_hhp_flag_equals_study30_main_set_for_any_member():
    cov, cls, ton = _inputs()
    g = gap_list(cov, ton, cls, CENSUS, SYN).set_index("family")
    main = set(cls.loc[cls["in_main_set"].astype(str) == "True", "active_key"])
    for fam, r in g.iterrows():
        assert bool(r["hhp_flag"]) == bool(set(r["members"].split("; ")) & main), fam


def test_zero_tonnage_kept_and_labelled_and_census_absence_distinct():
    cov, cls, ton = _inputs()
    g = gap_list(cov, ton, cls, CENSUS, SYN)
    z = g[~g["in_consumption_table"]]
    assert len(z) > 0 and (z["t_2024_25_upper"] == 0).all()
    assert g["in_census"].dtype == bool and (g.loc[~g["in_census"], "n_food_pairs"] == 0).all()


def test_sorted_by_upper_bound_tonnage():
    cov, cls, ton = _inputs()
    g = gap_list(cov, ton, cls, CENSUS, SYN)
    assert g["t_2024_25_upper"].is_monotonic_decreasing
