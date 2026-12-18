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


def test_i2_body_level_tables_and_paragraphs_kept_beside_sections():
    from pws.lit.fulltext import sections
    xml = ("<article><front><article-meta><title-group><article-title>T</article-title></title-group></article-meta>"
           "</front><body><sec><title>Methods</title><p>water sampled</p></sec><p>Direct paragraph 4.4</p>"
           "<table-wrap><table><tr><td>DDT 9.9</td></tr></table></table-wrap></body></article>")
    text = sections(xml)
    assert "water sampled" in text and "Direct paragraph 4.4" in text and "DDT 9.9" in text


def test_i5_a_blank_line_inside_a_block_is_refused_not_truncated():
    import pytest
    from pws.lit.ft import _block
    reply = "ROWS\na,b,c\n1,2,3\n\n4,5,6\n"
    with pytest.raises(ValueError):
        _block(reply, "ROWS")
    ok = "ROWS\na,b,c\n1,2,3\n\nNOTES\nfield,row,note\n"
    assert _block(ok, "ROWS") == [["a", "b", "c"], ["1", "2", "3"]]
    prose = "ROWS\na,b,c\n1,2,3\n\nThat is all.\n"
    assert _block(prose, "ROWS") == [["a", "b", "c"], ["1", "2", "3"]]


def test_i5_blank_lines_before_the_header_are_still_skipped():
    from pws.lit.ft import _block
    assert _block("ROWS\n\na,b\n1,2\n\nNOTES\n", "ROWS") == [["a", "b"], ["1", "2"]]


def _ft():
    return _load_test("test_ft_runner.py")


def _three_replies(t, root):
    good = {"pmid:1": t.reply("pmid:1", rows=[t.row("pmid:1")]), "pmid:2": t.reply("pmid:2", "exclude", "review"),
            "pmid:3": t.reply("pmid:3", "exclude", "not_india")}
    t.answer(root, "pass1", good)
    t.answer(root, "pass2", good)


def test_i3_collect_refuses_a_paper_with_text_but_no_prompt(tmp_path):
    import pytest
    t = _ft()
    t.setup(tmp_path)
    t.runner().main(["write"], root=tmp_path)
    _three_replies(t, tmp_path)
    st = pd.read_csv(tmp_path / "data/lit/fulltext/status.csv", dtype=str)
    st.loc[st["key"] == "pmid:4", ["source", "chars"]] = ["author_pdf", "800"]      # text arrived, write not re-run
    st.to_csv(tmp_path / "data/lit/fulltext/status.csv", index=False)
    with pytest.raises(ValueError, match="pmid:4"):
        t.runner().main(["collect"], root=tmp_path)


def test_i3_collect_refuses_to_overwrite_verified_rows(tmp_path):
    import pytest
    t = _ft()
    t.setup(tmp_path)
    t.runner().main(["write"], root=tmp_path)
    _three_replies(t, tmp_path)
    t.runner().main(["collect"], root=tmp_path)
    (tmp_path / "data/lit/verification").mkdir(parents=True)
    pd.DataFrame({"row_id": ["x"], "field": ["max_value"], "before": ["1"], "after": ["2"], "by": ["adjudicator"]}).to_csv(
        tmp_path / "data/lit/verification/corrections.csv", index=False)
    with pytest.raises(ValueError, match="verification"):
        t.runner().main(["collect"], root=tmp_path)


def test_i4_headline_counts_only_the_analysed_eras(tmp_path):
    """Rows sampled before 2000 inside an included study appear in the supplement only, so the headline's flags and
    detected counts must not count them (they would not reconcile with Tables 2 and 3)."""
    import json
    t = _load_test("test_analysis.py")
    h0 = t.setup(tmp_path)
    rows = pd.read_csv(tmp_path / "data/lit/extraction/rows.csv", dtype=str, keep_default_na=False)
    old = rows.iloc[[0]].copy()
    old["sampling_start"], old["sampling_end"], old["max_value"], old["detected"] = "1997", "1998", "50", "yes"
    old["row_id"] = old["row_id"] + "|1990s"
    pd.concat([rows, old]).to_csv(tmp_path / "data/lit/extraction/rows.csv", index=False)
    t.runner().main([], root=tmp_path)
    h = json.loads((tmp_path / "outputs/lit/headline.json").read_text(encoding="utf-8"))
    for k in ("drinking_flags", "source_flags"):
        assert h[k] == h0[k]
    assert h["drinking_detected_rows_by_census_state"] == h0["drinking_detected_rows_by_census_state"]
    assert h["source_detected_rows_by_census_state"] == h0["source_detected_rows_by_census_state"]
    assert h["n_rows"] == h0["n_rows"] + 1 and h["n_rows_before_2000"] == h0["n_rows_before_2000"] + 1


def test_i6_a_retraction_is_never_undone_by_a_later_check(tmp_path):
    m = _load("16_retractions.py")
    (tmp_path / "data/lit").mkdir(parents=True)
    pd.DataFrame({"key": ["pmid:1", "pmid:1", "pmid:2"], "verdict": ["retracted", "unreachable", "not_retracted"],
                  "checked_on": ["2026-12-18", "2026-12-19", "2026-12-18"]}).to_csv(
        tmp_path / "data/lit/retractions.csv", index=False)
    assert m.excluded_as_retracted(tmp_path) == {"pmid:1"}


def test_i6_prisma_and_full_text_never_count_a_retracted_paper_twice():
    from pws.lit.prisma import counts
    t = _load_test("test_analysis.py")
    rows, records, ta, retractions, status, dec, reports = t.inputs()
    retractions = pd.DataFrame({"key": ["pmid:7", "pmid:7"], "verdict": ["retracted", "unreachable"],
                                "checked_on": ["2026-12-18", "2026-12-19"]})
    n = counts(records, ta, retractions, status, dec, reports, rows=rows).set_index("stage")["n"]
    assert n["retracted"] == 1 and n["not_retrieved"] == 0
    assert n["sought_full_text"] == n["not_retrieved"] + n["assessed"]


def test_i6_full_text_candidates_leave_out_retracted_papers(tmp_path):
    t = _ft()
    t.setup(tmp_path)
    (tmp_path / "data/lit").mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"key": ["pmid:4"], "verdict": ["retracted"], "checked_on": ["2026-12-18"]}).to_csv(
        tmp_path / "data/lit/retractions.csv", index=False)
    assert "pmid:4" not in t.runner()._candidates(tmp_path, "search")
