from pathlib import Path

import pandas as pd

from pws.coverage import STATES, coverage
from pws.indian import annex_d, is10500
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
SYN = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
UNI = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
EM = pd.read_csv(D / "who_entry_map.csv", keep_default_na=False)
AV = pd.read_csv(D / "assess_via.csv")


def _cov():
    return coverage(UNI, SYN, is10500(), annex_d(), entries(), EM, AV).set_index("active_key")


def test_one_row_per_active_and_states_add_up():
    c = _cov()
    assert len(c) == len(UNI) and c.index.is_unique
    for col, allowed in STATES.items():
        assert set(c[col]) <= allowed, col
        assert c[col].value_counts().sum() == len(UNI)


def test_chlorpyrifos_is_named_in_both_standards_and_has_a_who_value():
    r = _cov().loc["chlorpyrifos"]
    assert (r["is10500"], r["annexd"], r["who"]) == ("named_limit", "named_limit", "guideline_value")
    assert float(r["who_value_ug_l"]) == 30 and float(r["is10500_ug_l"]) == 30


def test_glyphosate_salts_are_not_covered_in_india_and_no_value_with_a_health_based_value_in_who():
    c = _cov()
    for k in ("glyphosate-ammonium", "glyphosate-isopropylammonium", "glyphosate-potassium"):
        assert c.loc[k, "is10500"] == "not_covered" and c.loc[k, "who"] == "health_based_value_only"
    assert float(c.loc["glyphosate-ammonium", "who_value_ug_l"]) == 900


def test_alpha_cypermethrin_is_assessed_through_its_alias_and_not_by_widening():
    c = _cov()
    assert c.loc["alpha-cypermethrin", "who"] == "excluded" and c.loc["cypermethrin", "who"] == "excluded"
    assert c.loc["lambda-cyhalothrin", "who"] == "not_covered"


def test_mancozeb_is_not_covered_by_the_ethylene_thiourea_row():
    c = _cov()
    assert c.loc["mancozeb", "who"] == "not_covered" and c.loc["mancozeb", "is10500"] == "not_covered"


def test_esters_and_salts_of_2_4_d_share_the_family():
    c = _cov()
    for k in ("2,4-d", "2,4-d-ethyl", "2,4-d-sodium"):
        assert c.loc[k, "is10500"] == "named_limit" and c.loc[k, "who"] == "guideline_value"


def test_hch_lindane_and_aldrin_dieldrin():
    c = _cov()
    assert c.loc["hch", "is10500"] == "named_limit" and c.loc["lindane", "is10500"] == "named_limit"
    assert c.loc["aldrin", "is10500"] == "named_limit" and c.loc["dieldrin", "is10500"] == "named_limit"
    assert c.loc["dieldrin", "who"] == "guideline_value"


def test_fssai_is_generic_for_every_non_biological_active_and_named_where_in_annex_d():
    c = _cov()
    nb = c[c["kind"] != "biological"]
    assert set(nb["fssai"]) == {"generic_by_wording", "named_limit"}
    assert c.loc["chlorpyrifos", "fssai"] == "named_limit" and c.loc["mancozeb", "fssai"] == "generic_by_wording"


def test_biological_products_are_not_classified_in_every_regime():
    c = _cov()
    bio = c[c["kind"] == "biological"]
    assert len(bio) == 20 and set(bio["is10500"]) == {"not_classified"} and set(bio["who"]) == {"not_classified"}
    assert set(bio["fssai"]) == {"not_classified"}


def test_pyriproxyfen_strongest_who_state_and_both_entries_listed():
    r = _cov().loc["pyriproxyfen"]
    assert r["who"] == "no_value_established" and "8.12:excluded" in r["who_entries"] and "8.18:no_value_established" in r["who_entries"]


def test_registered_counts_for_the_headline_regimes():
    c = _cov()
    reg = c[(c["on_registered"].astype(str) == "True") & (c["kind"] != "biological")]
    assert len(reg) == 346
    assert (reg["is10500"] == "named_limit").sum() == (reg["annexd"] == "named_limit").sum()
