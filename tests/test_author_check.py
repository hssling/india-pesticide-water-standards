from pathlib import Path

import pandas as pd
import pytest

from pws.check import compare_answers, draw_sample

ROOT = Path(__file__).resolve().parents[1]


def _cov():
    rows = []
    for i in range(120):
        rows.append({"active_key": f"a{i}", "kind": "active", "status": ["registered", "banned", "restricted_registered"][i % 3],
                     "is10500": "named_limit" if i % 10 == 0 else "not_covered",
                     "who": ["guideline_value", "not_covered", "excluded", "no_value_established", "health_based_value_only"][i % 5],
                     "is10500_ug_l": 1.0 if i % 10 == 0 else None, "who_value_ug_l": 2.0 if i % 5 in (0, 4) else None})
    return pd.DataFrame(rows)


def test_sample_is_seeded_sized_and_stratified():
    a, b = draw_sample(_cov(), seed=32), draw_sample(_cov(), seed=32)
    assert a.equals(b) and len(a) == 60 and not a.duplicated(["active_key", "question"]).any()
    assert set(a["question"]) == {"is10500", "who"}
    assert (a["question"] == "is10500").sum() >= 15 and a.loc[a["question"] == "who", "state"].nunique() >= 4


def test_comparison_reports_each_disagreement_including_values():
    key = pd.DataFrame({"active_key": ["x", "y"], "question": ["who", "is10500"], "state": ["guideline_value", "named_limit"], "value": [30.0, 2.0]})
    ans = pd.DataFrame({"active_key": ["x", "y"], "question": ["who", "is10500"], "state": ["guideline_value", "named_limit"], "value": [3.0, 2.0]})
    r = compare_answers(key, ans)
    assert r["n_checked"] == 2 and r["n_disagree"] == 1 and r["disagreements"].iloc[0]["active_key"] == "x"


def test_blind_file_has_no_state_or_value():
    f = ROOT / "outputs" / "author_check_blind.csv"
    if not f.exists():
        pytest.skip("run src/09_author_check.py first")
    assert list(pd.read_csv(f).columns) == ["active_key", "question"]
