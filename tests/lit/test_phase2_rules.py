"""Phase 2 Task 1: study 32's screening, routing and check rules replace study 27's."""
import inspect
import math

import pandas as pd
import pytest

from pws.lit import check, review, rules
from pws.lit.eligibility import EXCLUSION_REASONS
from pws.lit.screen import TA_REASONS


def test_ta_reasons_are_study32():
    assert TA_REASONS == ("not_india", "no_water_matrix", "no_field_samples", "modelling_only", "review",
                          "no_pesticide_measured", "before_2000", "not_english", "duplicate_text")
    assert set(TA_REASONS) <= set(EXCLUSION_REASONS) | {"duplicate_text"}
    assert not any("poison" in r for r in TA_REASONS)


def test_ta_route():
    assert review.ta_route("include", "exclude", "", "not_india") == "full_text"
    assert review.ta_route("Exclude ", "exclude", "", "") == "exclude"
    assert review.ta_route("exclude", "exclude", "review", "not_india") == "chase"
    assert review.ta_route("exclude", "exclude", "review: a 2026 scoping review", "review") == "chase"
    assert review.ta_route("exclude", "exclude", "Review", "no_water_matrix") == "chase"
    assert review.ta_route("exclude", "exclude", "not_india", "no_water_matrix") == "exclude"
    assert review.ta_route("exclude", "exclude", "duplicate_text review_of_X", "not_india") == "exclude"


def test_no_ta_keep():
    assert not hasattr(review, "ta_keep")
    assert not hasattr(review, "_poisoning_reason")


def test_agreement():
    out = review.agreement({"a": "include", "b": "exclude", "c": "include"},
                           {"a": "include", "b": "include", "c": "include"})
    assert out["n"] == 3 and out["percent"] == pytest.approx(66.667, abs=1e-3)
    same = review.agreement({"a": "include", "b": "include"}, {"a": "include", "b": "include"})
    assert same["percent"] == 100 and math.isnan(same["kappa"])
    with pytest.raises(ValueError):
        review.agreement({"a": "include"}, {"b": "include"})


def test_check_fields():
    assert check.VERIFY_FIELDS == rules.verify_fields()
    assert check.AUTHOR_CHECK_FIELDS == ("state", "water_type", "sampling_start", "n_samples", "analyte_reported",
                                         "detected", "detection_frequency", "max_value", "value_unit", "lod_value")
    assert check.OPTIONAL_FIELDS == ("n_samples", "detection_frequency", "max_value", "value_unit", "lod_value")  # final review C1
    assert check.EXCLUSION_CHECK_FIELDS == ("decision", "reason")
    assert "molecule" not in check.AUTHOR_CHECK_FIELDS
    base = dict(state="Punjab", water_type="tap", sampling_start=2015, n_samples=20, analyte_reported="chlorpyrifos",
                detected="yes", detection_frequency=40, max_value="", value_unit="ug/L", lod_value=0.01)
    rows = pd.DataFrame([{**base, "row_id": "S1|punjab|tap|chlorpyrifos"},
                         {**base, "row_id": "S2|punjab|tap|chlorpyrifos", "max_value": "3.2"}])
    key = check.author_key(rows)
    assert key.columns[0] == "record_id" and key.columns.tolist()[1:] == list(check.AUTHOR_CHECK_FIELDS)
    assert key["max_value"].tolist() == ["n/a", "3.2"]
    assert key["record_id"].tolist() == ["S1|punjab|tap|chlorpyrifos", "S2|punjab|tap|chlorpyrifos"]
    with pytest.raises(ValueError, match="row_id"):
        check.author_key(rows.drop(columns="row_id"))


def test_author_key_n_a_is_an_agreement():
    base = dict(state="Punjab", water_type="tap", sampling_start=2015, n_samples=20, analyte_reported="ddt",
                detected="no", detection_frequency="", max_value="", value_unit="ug/L", lod_value="")
    rows = pd.DataFrame([{**base, "row_id": f"S{i}"} for i in range(30)])
    key = check.author_key(rows)
    assert check.error_rate(key, key)[0] == 0.0 and check.fields_to_redo(key, key) == []


def test_draw_defaults():
    params = inspect.signature(check.draw_sample).parameters
    assert params["seed"].default == 32 and params["strata"].default == "water_type"
    assert inspect.signature(check.draw_excluded).parameters["seed"].default == 32
    assert inspect.signature(check.write_sample).parameters["seed"].default == 32
