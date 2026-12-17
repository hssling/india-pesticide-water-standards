import json
from pathlib import Path

import pandas as pd
import pytest

from pws.lit.context import (CANONICAL_UNITS, build_nfhs5_water, dppqs_value, load_dppqs_state, load_nfhs5_water,
                             state_ranks)

FIX = Path(__file__).parent / "fixtures" / "dhs_small.json"


def test_build_drops_composites_and_renames_units():
    t = build_nfhs5_water(json.loads(FIX.read_text(encoding="utf-8"))).set_index("state")
    assert set(t.index) == {"Punjab", "Jammu & Kashmir", "Delhi"}          # composite dropped, '..' stripped, New Delhi renamed
    assert t.loc["Punjab", "groundwater_main_source_pct"] == pytest.approx(42.0)   # tubewell + protected + unprotected well
    assert t.loc["Jammu & Kashmir", "groundwater_main_source_pct"] == pytest.approx(14.0)
    assert t.loc["Punjab", "no_treatment_pct"] == 60.0
    assert (t["source_doc"] == "DHS Program API, NFHS-5 (IA2020DHS), subnational").all()


def test_committed_nfhs5_table_has_the_36_units_and_valid_shares():
    t = load_nfhs5_water()
    assert len(t) == 36 and set(t["state"]) == set(CANONICAL_UNITS)
    assert not {"Jammu, Kashmir & Ladakh", "Bihar, inc Jharkhand"} & set(t["state"])
    for col in ("groundwater_main_source_pct", "surface_water_pct", "piped_dwelling_pct", "no_treatment_pct"):
        assert t[col].between(0, 100).all(), col
    assert (t["groundwater_main_source_pct"] + t["piped_dwelling_pct"] + t["surface_water_pct"] <= 100.5).all()
    assert t["source_doc"].astype(bool).all() and t["indicators"].astype(bool).all()


def test_dppqs_values_and_markers():
    assert dppqs_value("1716.451") == 1716.451
    assert pd.isna(dppqs_value("NR")) and pd.isna(dppqs_value("Organic State"))
    t = load_dppqs_state().set_index("state")
    assert len(t) == 36 and set(t.index) == set(CANONICAL_UNITS)
    assert t.loc["Sikkim", "note_2024_25"] == "Organic State" and pd.isna(t.loc["Sikkim", "t_2024_25"])
    assert t.loc["Uttar Pradesh", "t_2024_25"] == pytest.approx(13733.51)
    assert t.loc["Tripura", "note_2024_25"] == "NR"


def test_state_ranks_ties_take_the_minimum_rank():
    df = pd.DataFrame({"state": ["A", "B", "C"], "x": [5.0, 5.0, 1.0]})
    r = state_ranks(df, ["x"])
    assert list(r["x_rank"]) == [1, 1, 3]
    df2 = pd.DataFrame({"state": ["A", "B"], "x": [float("nan"), 2.0]})
    assert pd.isna(state_ranks(df2, ["x"]).loc[0, "x_rank"])                  # not reported is unranked, never last
