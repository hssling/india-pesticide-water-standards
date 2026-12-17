import pytest

from pws.lit.eligibility import EXCLUSION_REASONS, WATER_TYPES, era, exclusion_reason, is_source_water
from pws.lit.extract_schema import EXTRACTION_FIELDS


def _rec(**kw):
    base = dict(india=True, matrices=["groundwater"], field_samples=True, modelling_only=False, review=False,
                pesticide_measured=True, quantitative=True, sampling_start=2010, language="en", duplicate_of="")
    return {**base, **kw}


def test_vocabulary_is_exactly_the_registered_one():
    assert EXCLUSION_REASONS == ("not_india", "no_water_matrix", "no_field_samples", "modelling_only", "review",
                                 "no_pesticide_measured", "no_quantitative_result", "no_sampling_year_or_place", "before_2000", "not_english",
                                 "duplicate_population", "full_text_not_retrieved")
    assert WATER_TYPES == ("tap", "handpump_borewell", "dug_well", "packaged", "groundwater_other", "surface")


def test_exclusion_reasons_in_order():
    assert exclusion_reason(_rec()) is None
    assert exclusion_reason(_rec(matrices=["soil"])) == "no_water_matrix"
    assert exclusion_reason(_rec(matrices=["soil", "groundwater"])) is None
    assert exclusion_reason(_rec(india=False, matrices=["soil"])) == "not_india"        # first reason wins
    assert exclusion_reason(_rec(field_samples=False)) == "no_field_samples"
    assert exclusion_reason(_rec(modelling_only=True)) == "modelling_only"
    assert exclusion_reason(_rec(review=True)) == "review"
    assert exclusion_reason(_rec(sampling_start=1998)) == "before_2000"
    assert exclusion_reason(_rec(language="hi")) == "not_english"
    assert exclusion_reason(_rec(duplicate_of="S1")) == "duplicate_population"


def test_source_water_and_era():
    assert is_source_water("surface") and is_source_water("groundwater_other")
    assert not is_source_water("tap") and not is_source_water("handpump_borewell")
    assert era(2014) == "2000-2014" and era(2015) == "2015-"
    with pytest.raises(ValueError):
        era(1998)
    with pytest.raises(ValueError):
        is_source_water("sea")


def test_extraction_fields():
    assert EXTRACTION_FIELDS[:3] == ("study_id", "pmid_or_doi", "state")
    assert "per_sample_counts_above_0_1" in EXTRACTION_FIELDS and len(EXTRACTION_FIELDS) == len(set(EXTRACTION_FIELDS)) == 23
