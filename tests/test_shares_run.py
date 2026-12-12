from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "outputs" / "consumption_share.csv"


def _s():
    if not F.exists():
        pytest.skip("run src/04_shares.py first")
    return pd.read_csv(F)


def test_bounds_ordered_and_states_present():
    s = _s()
    assert (s["lower_t"] <= s["upper_t"] + 1e-9).all()
    assert set(s["state"]) == {"is10500_named", "who_guideline_value", "who_assessed_any", "gap_neither", "either_named_or_assessed"}


def test_union_state_is_at_least_each_member():
    s = _s()
    for y, g in s.groupby("year"):
        g = g.set_index("state")["upper_t"]
        assert g["either_named_or_assessed"] >= max(g["is10500_named"], g["who_assessed_any"]) - 1e-9


def test_gap_and_union_cover_the_identified_registered_tonnage():
    s = _s()
    for y, g in s.groupby("year"):
        g = g.set_index("state")
        total = g.loc["gap_neither", "total_chemical_t"] - g.loc["gap_neither", "unmatched_t"] - g.loc["gap_neither", "unregistered_t"]
        assert g.loc["gap_neither", "upper_t"] + g.loc["either_named_or_assessed", "upper_t"] >= total - 1e-6, y


def test_provisional_year_is_flagged_and_apart():
    s = _s()
    assert set(s.loc[s["provisional"], "year"]) == {"2025-26"} and not s.loc[s["year"] != "2025-26", "provisional"].any()


def test_total_chemical_tonnage_matches_study30():
    s = _s()
    t30 = pd.read_csv(ROOT.parent / "india-highly-hazardous-pesticides" / "outputs" / "consumption_share.csv")
    t30 = t30[t30["set"] == "main_set"].set_index("year")["total_chemical_t"]
    for y, g in s.groupby("year"):
        assert abs(g["total_chemical_t"].iloc[0] - t30[y]) < 1e-6, y


def test_unregistered_band_names_dichlorvos_and_is_separate():
    f = ROOT / "outputs" / "consumption_unregistered_names.csv"
    if not f.exists():
        pytest.skip("run src/04_shares.py first")
    u = pd.read_csv(f)
    assert "Diclorvos" in set(u["name"]) or any("dichlorvos" in str(p).lower() for p in u["families"])
