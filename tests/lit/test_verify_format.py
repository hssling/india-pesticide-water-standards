"""Phase 2 Task 12: verifier points that differ only in how a value is written never reach the adjudicator."""
from pws.lit.check import formatting_only


def test_a_month_in_the_verifier_date_matches_the_primary_year():
    assert formatting_only("sampling_start", "2003", "2003-10")
    assert formatting_only("sampling_end", "2015", "April 2015")
    assert not formatting_only("sampling_end", "2003", "2004-01")
    assert not formatting_only("sampling_start", "2014", "2014 to 2016")     # two years: a real reading, not a spelling
    assert not formatting_only("sampling_start", "", "2014-09")              # a blank is never a spelling


def test_unit_spellings_agree_but_different_units_do_not():
    assert formatting_only("value_unit", "ug/L", "µg/L")
    assert formatting_only("value_unit", "μg L-1", "ug/L")
    assert formatting_only("lod_unit", "mg/L", "mgl-1")
    assert formatting_only("value_unit", "ng/L", "ng l-1")
    assert not formatting_only("value_unit", "ug/L", "ppb")                 # copy as printed: ppb is not a spelling of ug/L
    assert not formatting_only("value_unit", "ug/L", "ng/L")
    assert not formatting_only("value_unit", "", "µg/L")


def test_greek_and_prime_spellings_of_an_analyte_agree():
    assert formatting_only("analyte_reported", "alpha-HCH", "α-HCH")
    assert formatting_only("analyte_reported", "o,p'-DDE", "o,p′-DDE")
    assert formatting_only("analyte_reported", "gamma-HCH", "γ-HCH")
    assert not formatting_only("analyte_reported", "alpha-HCH", "β-HCH")


def test_other_fields_are_never_formatting():
    assert not formatting_only("max_value", "1.2", "1.2 ")
    assert not formatting_only("water_type", "surface", "surface water")
