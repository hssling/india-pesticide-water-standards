import pytest

from pws.lit.analytes import resolve_analyte
from pws.lit.exceed import benchmarks, detection_state, exceed_flag, match_for, to_ugL


def test_units_convert_to_ug_per_litre():
    assert to_ugL(0.0001, "mg/L") == pytest.approx(0.1)
    assert to_ugL(150, "ng/L") == pytest.approx(0.15)
    assert to_ugL(2, "ppb") == 2 and to_ugL(2, "µg/L") == 2 and to_ugL(2, "μg/l") == 2 and to_ugL(2, "ug L-1") == 2
    assert to_ugL(0.001, "ppm") == pytest.approx(1) and to_ugL(500, "ppt") == pytest.approx(0.5)


@pytest.mark.parametrize("unit", ["mg/kg", "ug/kg", "µg/g", "ng/g", "furlongs"])
def test_solid_matrix_or_unknown_units_are_refused(unit):
    with pytest.raises(ValueError):
        to_ugL(1, unit)


def test_detection_states():
    assert detection_state(True, False, 0.5, 0.1) == "not_detected_lod_high"
    assert detection_state(True, False, 0.01, 0.1) == "not_detected"
    assert detection_state(True, False, None, 0.1) == "not_detected_lod_high"   # an unstated LOD cannot clear a benchmark
    assert detection_state(False, None, None, 0.1) == "not_tested"
    assert detection_state(True, True, 0.5, 0.1) == "detected"


def test_exact_match_flags():
    assert exceed_flag(0.15, "detected", "exact", 0.1) == "above"
    assert exceed_flag(0.1, "detected", "exact", 0.1) == "not_above"           # equal is not above
    assert exceed_flag(None, "not_detected", "exact", 0.1) == "not_above"
    assert exceed_flag(None, "not_detected_lod_high", "exact", 0.1) == "cannot_judge"
    assert exceed_flag(None, "detected", "exact", 0.1) == "cannot_judge"        # detected, no value reported


def test_a_component_can_only_prove_the_sum_is_above():
    assert exceed_flag(2.0, "detected", "component", 1.0) == "above"
    assert exceed_flag(0.5, "detected", "component", 1.0) == "cannot_judge"
    assert exceed_flag(None, "not_detected", "component", 1.0) == "cannot_judge"


def test_a_sum_can_only_prove_each_member_is_not_above():
    assert exceed_flag(0.05, "detected", "sum", 0.1) == "not_above"
    assert exceed_flag(5.0, "detected", "sum", 0.1) == "cannot_judge"


def test_no_benchmark_or_no_match_cannot_judge_and_not_tested_is_refused():
    assert exceed_flag(5.0, "detected", "exact", None) == "cannot_judge"
    assert exceed_flag(5.0, "detected", "none", 0.1) == "cannot_judge"
    with pytest.raises(ValueError):
        exceed_flag(None, "not_tested", "exact", 0.1)


def test_benchmarks_read_is10500_and_who():
    b = benchmarks("atrazine", "Atrazine")
    assert b == {"is10500": 2.0, "benchmark_0_1": 0.1, "who_gv": 100.0}
    assert benchmarks("imidacloprid", None) == {"is10500": None, "benchmark_0_1": 0.1, "who_gv": None}
    assert benchmarks("hch", "Alpha HCH")["is10500"] == 0.01
    assert benchmarks("endosulfan", "Endosulfan")["who_gv"] is None          # WHO health-based value only, not a GV


def test_match_rules_per_benchmark():
    m = resolve_analyte
    assert match_for(m("total DDT"), "is10500") == "exact"
    assert match_for(m("p,p'-DDE"), "is10500") == "component"
    assert match_for(m("Dieldrin"), "is10500") == "component"
    assert match_for(m("aldrin + dieldrin"), "is10500") == "exact"
    assert match_for(m("alpha-HCH"), "is10500") == "exact"
    assert match_for(m("total HCH"), "is10500") == "none"
    assert match_for(m("Atrazine"), "is10500") == "exact"
    assert match_for(m("total HCH"), "benchmark_0_1") == "sum"
    assert match_for(m("p,p'-DDE"), "benchmark_0_1") == "exact"
    assert match_for(m("Atrazine"), "who_gv") == "component"     # WHO's value covers atrazine with its chloro-s-triazine metabolites
    assert match_for(m("total DDT"), "who_gv") == "exact"
    assert match_for(m("Chlorpyriphos"), "who_gv") == "exact"
    assert match_for(m("heptachlor epoxide"), "who_gv") == "none"
    assert match_for(m("xyz"), "benchmark_0_1") == "none"
