import pandas as pd

from pws.lit.check import draw_sample
from pws.lit.extract_schema import EXTRACTION_FIELDS
from pws.lit.rules import AUTHOR_CHECK, MODELS, STOP_RULE_RECORDS, verify_fields


def test_pinned_models_and_rules():
    assert MODELS == {"primary": "claude-sonnet-5-5", "second": "claude-haiku-5-5", "adjudicator": "claude-sonnet-5-5",
                      "verifier": "claude-sonnet-5-5"}
    assert AUTHOR_CHECK == {"n_included": 60, "n_excluded": 20, "seed": 32, "threshold": 0.05, "min_per_field": 20,
                            "strata": "water_type"}
    assert STOP_RULE_RECORDS == 1000


def test_every_value_field_is_fully_verified():
    v = verify_fields()
    assert set(v) == {"water_type", "analyte_reported", "lod_value", "lod_unit", "detected", "detection_frequency",
                      "central_value", "central_type", "max_value", "value_unit", "per_sample_counts_above_0_1",
                      "n_samples", "sampling_start", "sampling_end"}
    assert set(v) <= set(EXTRACTION_FIELDS)


def test_the_author_sample_is_deterministic_and_stratified_by_water_type():
    types = ["tap"] * 50 + ["surface"] * 40 + ["handpump_borewell"] * 30
    df = pd.DataFrame({"record_id": [f"R{i:03d}" for i in range(120)], "water_type": types})
    a = draw_sample(df, n=AUTHOR_CHECK["n_included"], seed=AUTHOR_CHECK["seed"], strata=AUTHOR_CHECK["strata"])
    b = draw_sample(df.sample(frac=1, random_state=1), n=60, seed=32, strata="water_type")
    assert a["record_id"].tolist() == b["record_id"].tolist() and len(a) == 60
    assert a["water_type"].value_counts().min() >= 10
