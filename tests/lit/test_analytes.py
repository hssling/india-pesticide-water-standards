import pandas as pd
import pytest

from pws.lit.analytes import AnalyteMatch, census_state, resolve_analyte, v1_status


def _r(name):
    return resolve_analyte(name)


def test_gamma_hch_and_lindane_resolve_to_lindane_not_hch():
    for name in ("gamma-HCH", "γ-HCH", "Lindane", "gamma HCH"):
        m = _r(name)
        assert (m.parent_key, m.kind, m.is10500_row) == ("lindane", "parent", "Lindane (gamma-HCH)"), name


def test_hch_isomers_keep_their_own_row():
    assert (_r("beta-HCH").parent_key, _r("beta-HCH").kind, _r("beta-HCH").is10500_row) == ("hch", "isomer", "Beta HCH")
    assert _r("α-HCH").is10500_row == "Alpha HCH" and _r("delta-HCH").is10500_row == "Delta HCH"


def test_total_hch_is_a_sum_with_no_is10500_row():
    for name in ("total HCH", "ΣHCH", "HCH"):
        m = _r(name)
        assert (m.parent_key, m.kind, m.is10500_row) == ("hch", "sum", None), name


def test_dde_is_a_ddt_metabolite_under_the_ddt_row():
    m = _r("p,p'-DDE")
    assert (m.parent_key, m.kind, m.is10500_row) == ("ddt", "metabolite", "DDT")
    assert _r("p,p’-DDT").kind == "isomer" and _r("total DDT").kind == "sum"


def test_aldrin_plus_dieldrin_is_a_sum_on_the_combined_row():
    m = _r("aldrin + dieldrin")
    assert (m.kind, m.is10500_row) == ("sum", "Aldrin/ Dieldrin")
    assert _r("Dieldrin").is10500_row == "Aldrin/ Dieldrin" and _r("Dieldrin").kind == "parent"


def test_endosulfan_sulphate_maps_to_the_endosulfan_row():
    m = _r("endosulfan sulphate")
    assert (m.parent_key, m.kind, m.is10500_row) == ("endosulfan", "metabolite", "Endosulfan")
    assert _r("alpha-endosulfan").kind == "isomer"


def test_spelling_variants_go_through_the_study24_synonyms():
    m = _r("Chlorpyriphos")
    assert (m.parent_key, m.kind, m.is10500_row) == ("chlorpyrifos", "parent", "Chlorpyrifos")
    assert _r("Methyl parathion").parent_key == "parathion-methyl"


def test_a_metabolite_not_in_the_row_definition_gets_no_row():
    m = _r("heptachlor epoxide")
    assert (m.parent_key, m.kind, m.is10500_row) == ("heptachlor", "metabolite", None)


def test_unknown_name_is_unmatched():
    m = _r("xyz-unknown")
    assert isinstance(m, AnalyteMatch) and (m.parent_key, m.kind, m.is10500_row) == (None, "unmatched", None)
    assert m.reported == "xyz-unknown"


def test_census_state_reads_v1_coverage():
    cov = pd.read_csv("outputs/coverage.csv", dtype=str, keep_default_na=False).set_index("active_key")
    expected = "neither" if cov.loc["imidacloprid", "who"] == "not_covered" else "who_only"
    assert census_state("imidacloprid") == expected
    assert census_state("ddt") == "named_is10500"          # restricted but still registered
    assert census_state("endosulfan") == "not_registered"  # banned
    assert v1_status("endosulfan") == "banned" and v1_status("ddt") == "restricted_registered"


def test_census_state_of_an_active_outside_the_census():
    assert census_state("not-an-active") == "not_registered"
    assert v1_status("not-an-active") == "not_in_census"
    with pytest.raises(ValueError):
        census_state(None)
