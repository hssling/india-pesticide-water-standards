"""Final-review fixes (Phase 2): each test reproduces one finding."""
import importlib.util
from pathlib import Path

import pandas as pd

from pws.lit.check import AUTHOR_CHECK_FIELDS, author_key, error_rate, fields_to_redo

ROOT = Path(__file__).resolve().parents[2]


def _rows(n=30, **over):
    base = {"row_id": [f"r{i}" for i in range(n)], "state": "Punjab", "water_type": "tap", "sampling_start": "2015",
            "n_samples": "", "analyte_reported": "atrazine", "detected": "no", "detection_frequency": "",
            "max_value": "", "value_unit": "", "lod_value": "0.01"}
    base.update(over)
    return pd.DataFrame(base)


def test_c1_a_perfect_author_never_triggers_a_redo_on_blank_counts_or_units():
    key = author_key(_rows())
    assert (key["n_samples"] == "n/a").all() and (key["value_unit"] == "n/a").all()
    answers = key.copy()
    for f in AUTHOR_CHECK_FIELDS:
        answers[f] = answers[f].replace("n/a", "")          # an author who leaves blanks instead of n/a
    for ans in (key.copy(), answers):
        rate, bad = error_rate(key, ans)
        assert rate == 0 and bad.empty
        assert fields_to_redo(key, ans) == []


def test_c1_an_unresolved_key_cell_is_never_scored():
    key = author_key(_rows(n_samples="unresolved"))
    answers = key.assign(n_samples="11")
    rate, bad = error_rate(key, answers)
    assert bad.empty and rate == 0


def _load(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "src" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _load_test(name):
    spec = importlib.util.spec_from_file_location("t_" + name[:-3], ROOT / "tests" / "lit" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_i1_sampled_rows_never_appear_in_the_unresolved_sheet(tmp_path):
    t = _load_test("test_lit_author_check.py")
    big_rows, runner, setup = t.big_rows, t.runner, t.setup
    rows = big_rows()
    setup(tmp_path, rows)
    runner().main(["draw"], root=tmp_path)
    key = pd.read_csv(tmp_path / "outputs/lit/author_check_key.csv", dtype=str)
    sampled = key["record_id"].iloc[0]
    pd.DataFrame({"id": ["V0001"], "key": [sampled.split("|")[0]], "row_id": [sampled], "field": ["max_value"],
                  "note": ["the table prints 8.8"]}).to_csv(tmp_path / "data/lit/verification/unresolved.csv", index=False)
    runner().main(["draw"], root=tmp_path)
    un = pd.read_excel(tmp_path / "outputs/lit/author_check_workbook.xlsx", sheet_name="unresolved", dtype=str)
    assert sampled not in set(un.get("row_id", pd.Series(dtype=str)))
    assert "8.8" not in " ".join(un.astype(str).to_numpy().ravel())
