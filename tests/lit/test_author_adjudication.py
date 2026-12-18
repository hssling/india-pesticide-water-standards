"""DEV-11: the adjudicated author check."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("author_adj", ROOT / "src" / "25_author_adjudication.py")
adj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adj)


def _reply(*lines):
    return "VALUES\nrow_id,field,value,note\n" + "\n".join(lines) + "\n"


def test_verdict_compares_the_settled_value_with_both_readings():
    assert adj.verdict("n_samples", "20", "88", "88", "") == "author"
    assert adj.verdict("n_samples", "20", "88", "20", "") == "ours"
    assert adj.verdict("n_samples", "20", "88", "42", "") == "neither"
    assert adj.verdict("n_samples", "20", "88", "unresolved", "") == "unresolved"
    assert adj.verdict("lod_value", "0.01-0.05", "0.05", "0.05", "same: a range") == "same"
    assert adj.verdict("lod_value", "", "0.05", "n/a", "") == "ours"          # blank and n/a are one reading
    assert adj.verdict("value_unit", "µg/L", "ppb", "ug/L", "") == "ours"     # spelling of a unit is not a difference


def test_rates_count_only_our_errors_over_applicable_cells():
    key = pd.DataFrame([{"record_id": f"r{i}", "n_samples": "5", "max_value": "n/a" if i else "3"} for i in range(4)])
    settled = pd.DataFrame([["r0", "n_samples", "author", "9"], ["r1", "n_samples", "ours", "5"],
                            ["r1", "max_value", "author", "7"], ["r2", "n_samples", "unresolved", "unresolved"]],
                           columns=["row_id", "field", "verdict", "adjudicated"])
    t = adj.rates(key, settled, ("n_samples", "max_value"))
    assert (t.loc["n_samples", "our_errors"], t.loc["n_samples", "n_applicable"]) == (1, 3)     # the unresolved is out
    assert (t.loc["max_value", "our_errors"], t.loc["max_value", "n_applicable"]) == (1, 2)


def test_apply_corrects_points_and_carried_rows_and_logs_them():
    rows = pd.DataFrame({"row_id": ["s|a", "s|b", "s|c"], "n_samples": ["20", "20", "20"], "max_value": ["1", "2", "3"]})
    lines = pd.DataFrame([["s|a", "n_samples", "88", "Table 1"], ["s|b", "n_samples", "88", "carried: Table 1"],
                          ["s|c", "max_value", "n/a", "a mean"], ["s|a", "max_value", "unresolved", "?"]],
                         columns=["row_id", "field", "value", "note"])
    out, log = adj.apply(rows, lines)
    assert list(out["n_samples"]) == ["88", "88", "20"] and list(out["max_value"]) == ["1", "2", ""]
    assert len(log) == 3 and set(log["by"]) == {"author_check"}


def test_a_missing_point_or_unknown_row_is_refused(tmp_path):
    asked = pd.DataFrame([["C01", "s|a", "n_samples"]], columns=["prompt", "row_id", "field"])
    with pytest.raises(ValueError, match="no adjudicated value"):
        adj.read_values(_reply('s|a,max_value,3,x'), "C01", asked, {"s|a"})
    with pytest.raises(ValueError, match="unknown row"):
        adj.read_values(_reply('s|a,n_samples,3,x', 's|z,n_samples,3,x'), "C01", asked, {"s|a"})
    with pytest.raises(ValueError, match="two values"):
        adj.read_values(_reply('s|a,n_samples,3,x', 's|a,n_samples,4,x'), "C01", asked, {"s|a"})


def test_a_ruling_replaces_the_settled_value_for_that_paper_and_field_only():
    lines = pd.DataFrame([["k1|a", "n_samples", "8", "x"], ["k1|a", "lod_value", "8", "x"], ["k10|a", "n_samples", "8", "x"]],
                         columns=["row_id", "field", "value", "note"])
    rulings = pd.DataFrame([["C21", "k1", "n_samples", "n/a", "why"]], columns=["prompt", "study", "field", "value", "reason"])
    out = adj.ruled(lines, rulings)
    assert list(out["value"]) == ["n/a", "8", "8"]
    assert out["note"][0].startswith("ruling: why") and out["note"][1] == "x"
