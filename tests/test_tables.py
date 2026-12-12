from pathlib import Path

import pandas as pd
import pytest

from pws.coverage import coverage
from pws.indian import annex_d, is10500
from pws.tables import registered_view, table1
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
SYN = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
UNI = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
EM = pd.read_csv(D / "who_entry_map.csv", keep_default_na=False)
AV = pd.read_csv(D / "assess_via.csv")


def _cov():
    return coverage(UNI, SYN, is10500(), annex_d(), entries(), EM, AV)


def test_table1_totals_tie_to_the_universe():
    reg = registered_view(_cov())
    assert len(reg) == 346 and reg["family"].nunique() == 341
    t = table1(_cov())
    for regime in ("is10500", "annexd", "fssai", "who"):
        r = t[t["regime"] == regime]
        assert r["n_keys"].sum() == 346 and r["n_families"].sum() == 341, regime


def test_q1a_equals_q1b():
    t = table1(_cov())
    a = t[(t["regime"] == "is10500") & (t["state"] == "named_limit")].iloc[0]
    b = t[(t["regime"] == "annexd") & (t["state"] == "named_limit")].iloc[0]
    assert (a["n_keys"], a["n_families"]) == (b["n_keys"], b["n_families"])


def test_overlap_cells_sum_to_registered_total():
    t = table1(_cov())
    o = t[t["regime"] == "overlap"]
    assert set(o["state"]) == {"named_and_who_guideline_value", "named_and_who_excluded_or_no_value", "named_and_who_other",
                               "who_assessed_not_named", "neither"}
    assert o["n_keys"].sum() == 346 and o["n_families"].sum() == 341


def test_banned_actives_are_outside_table1():
    reg = registered_view(_cov())
    assert not set(reg["status"]) & {"banned", "withdrawn", "refused"}
    assert set(reg["status"]) <= {"registered", "restricted_registered", "registered_with_banned_formulation"}


def test_real_run_values_are_internally_consistent():
    f = ROOT / "outputs" / "coverage.csv"
    if not f.exists():
        pytest.skip("run src/03_coverage.py first")
    c = pd.read_csv(f, keep_default_na=False)
    assert len(c) == 443 and c["active_key"].is_unique
