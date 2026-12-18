"""Phase 2 Task 15: the author-check draw, the blind workbook and the scoring."""
import importlib.util
from pathlib import Path

import pandas as pd

from pws.lit.check import fields_to_redo

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "tests" / "lit" / "fixtures" / "extraction_phase2.csv"


def runner():
    spec = importlib.util.spec_from_file_location("ac24", ROOT / "src" / "24_author_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def big_rows(n=120):
    base = pd.read_csv(FIX, dtype=str, keep_default_na=False)
    out = []
    for i in range(n):
        r = base.iloc[i % len(base)].copy()
        r["study_id"] = r["key"] = f"pmid:{100 + i // 6}"
        r["analyte_reported"] = f"{r['analyte_reported']} {i}"
        r["max_value"] = f"{7.123 + i:.3f}"
        r["row_id"] = f"{r['key']}|{r['state']}|{r['water_type']}|{r['analyte_reported'].lower()}"
        out.append(r)
    return pd.DataFrame(out).reset_index(drop=True)


def setup(tmp, rows):
    for d in ("data/lit/extraction", "data/lit/verification", "outputs/lit"):
        (tmp / d).mkdir(parents=True, exist_ok=True)
    rows.to_csv(tmp / "data/lit/extraction/rows.csv", index=False)
    keys = sorted(rows["key"].unique())
    excl = [f"pmid:{900 + i}" for i in range(25)]
    dec = pd.DataFrame({"key": keys + excl + ["pmid:999"], "set": "search",
                        "final_decision": ["include"] * len(keys) + ["exclude"] * 26,
                        "final_reason": [""] * len(keys) + ["not_india"] * 25 + ["full_text_not_retrieved"]})
    dec.to_csv(tmp / "data/lit/extraction/ft_decisions.csv", index=False)
    pd.DataFrame({"id": ["V0001"], "key": [keys[0]], "row_id": ["x"], "field": ["max_value"], "note": ["Table 2 unclear"]}).to_csv(
        tmp / "data/lit/verification/unresolved.csv", index=False)


def test_draw_is_stable(tmp_path):
    setup(tmp_path, big_rows())
    m = runner()
    m.main(["draw"], root=tmp_path)
    first = pd.read_csv(tmp_path / "outputs/lit/author_check_key.csv", dtype=str)["record_id"].tolist()
    m.main(["draw"], root=tmp_path)
    assert pd.read_csv(tmp_path / "outputs/lit/author_check_key.csv", dtype=str)["record_id"].tolist() == first
    assert len(first) == 60


def test_workbook_blind(tmp_path):
    setup(tmp_path, big_rows())
    runner().main(["draw"], root=tmp_path)
    key = pd.read_csv(tmp_path / "outputs/lit/author_check_key.csv", dtype=str)
    book = pd.read_excel(tmp_path / "outputs/lit/author_check_workbook.xlsx", sheet_name=None, dtype=str)
    text = " ".join(str(v) for sheet in book.values() for v in sheet.to_numpy().ravel())
    assert not any(v in text for v in key["max_value"])
    ex = book["exclusions"]
    assert len(ex) == 20 and ex["decision"].isna().all() and "full_text_not_retrieved" not in text
    assert "Table 2 unclear" in " ".join(book["unresolved"].astype(str).to_numpy().ravel())


def _key(n=60):
    return pd.DataFrame({"record_id": [f"r{i:02d}" for i in range(n)], "max_value": ["1"] * n})


def test_redo_threshold():
    key = _key()
    three = key.copy()
    three.loc[:2, "max_value"] = "9"
    assert fields_to_redo(key, three, threshold=0.05, fields=["max_value"], optional=(), min_applicable=20) == []
    four = key.copy()
    four.loc[:3, "max_value"] = "9"
    assert fields_to_redo(key, four, threshold=0.05, fields=["max_value"], optional=(), min_applicable=20) == ["max_value"]
    m = runner()
    assert m.verdict({"rows_overall": 0.05, "exclusions": 0.0}, []) == []
    assert m.verdict({"rows_overall": 0.0667, "exclusions": 0.0}, [])
    k19 = pd.DataFrame({"record_id": [f"r{i:02d}" for i in range(60)], "detected": "yes",
                        "max_value": ["1"] * 19 + ["n/a"] * 41})          # max_value applies to 19 rows only
    two = k19.copy()
    two.loc[:1, "max_value"] = "9"                                          # 2/19 = 10.5% in the field, 1.7% overall
    assert fields_to_redo(k19, two, threshold=0.05, fields=["detected", "max_value"], optional=("max_value",),
                          min_applicable=20) == []


def test_exclusions_scored():
    m = runner()
    key = pd.DataFrame({"record_id": [f"k{i}" for i in range(20)], "decision": "exclude", "reason": "not_india"})
    ans = key.copy()
    ans.loc[0, "decision"] = "include"
    rate, bad = m.score_exclusions(key, ans)
    assert rate == 0.05 and len(bad) == 1 and m.verdict({"rows_overall": 0.0, "exclusions": rate}, []) == []


def test_score_end_to_end(tmp_path):
    setup(tmp_path, big_rows())
    m = runner()
    m.main(["draw"], root=tmp_path)
    book = pd.read_excel(tmp_path / "outputs/lit/author_check_workbook.xlsx", sheet_name=None, dtype=str)
    key = pd.read_csv(tmp_path / "outputs/lit/author_check_key.csv", dtype=str, keep_default_na=False).set_index("record_id")
    rows = book["rows"].set_index("record_id")
    for f in m.SCORED_FIELDS:
        rows[f] = key.loc[rows.index, f]
    ex = book["exclusions"].assign(decision="exclude", reason="not_india")
    out = tmp_path / "answers.xlsx"
    with pd.ExcelWriter(out) as w:
        rows.reset_index().to_excel(w, sheet_name="rows", index=False)
        ex.to_excel(w, sheet_name="exclusions", index=False)
    assert m.main(["score", str(out)], root=tmp_path) == 0
    summary = pd.read_csv(tmp_path / "outputs/lit/author_check_summary.csv")
    assert summary.set_index("field").loc["EXCLUSIONS", "rate"] == 0


def unsampled_index(tmp, rows):
    """A row the seeded draw does not take (questions about sampled rows are withheld: final review I1)."""
    setup(tmp, rows)
    runner().main(["draw"], root=tmp)
    taken = set(pd.read_csv(tmp / "outputs/lit/author_check_key.csv", dtype=str)["record_id"])
    return next(i for i in rows.index if rows.loc[i, "row_id"] not in taken)


def test_extraction_unresolved_cells_reach_the_author(tmp_path):
    """A cell the full-text adjudicator left `unresolved` is listed for the author with the adjudicator's note."""
    rows = big_rows()
    u = unsampled_index(tmp_path, rows)
    rows.loc[u, "detection_frequency"] = "unresolved"
    setup(tmp_path, rows)
    pd.DataFrame({"key": [rows.loc[u, "key"]], "set": ["search"], "id": ["F0008"], "field": ["detection_frequency"],
                  "row": ["chlorpyrifos"], "note": ["67% of 26 or of 29 samples?"]}).to_csv(
        tmp_path / "data/lit/extraction/adjudication.csv", index=False)
    runner().main(["draw"], root=tmp_path)
    un = pd.read_excel(tmp_path / "outputs/lit/author_check_workbook.xlsx", sheet_name="unresolved", dtype=str)
    text = " ".join(un.astype(str).to_numpy().ravel())
    assert rows.loc[u, "row_id"] in text and "detection_frequency" in text
    assert "67% of 26 or of 29" in text
    assert "Table 2 unclear" in text  # verification points still listed


def test_a_point_unresolved_twice_is_asked_once(tmp_path):
    """Task 16: a cell left unresolved by the full-text adjudicator and again by the verification adjudicator is one
    question for the author, carrying both notes."""
    rows = big_rows()
    u = unsampled_index(tmp_path, rows)
    rows.loc[u, "n_samples"] = "unresolved"
    setup(tmp_path, rows)
    pd.DataFrame({"id": ["V0001"], "key": [rows.loc[u, "key"]], "row_id": [rows.loc[u, "row_id"]],
                  "field": ["n_samples"], "note": ["11 in abstract, 30 in tables"]}).to_csv(
        tmp_path / "data/lit/verification/unresolved.csv", index=False)
    pd.DataFrame({"key": [rows.loc[u, "key"]], "set": ["search"], "id": ["F0008"], "field": ["n_samples"],
                  "row": ["x"], "note": ["count unclear"]}).to_csv(tmp_path / "data/lit/extraction/adjudication.csv",
                                                                   index=False)
    runner().main(["draw"], root=tmp_path)
    un = pd.read_excel(tmp_path / "outputs/lit/author_check_workbook.xlsx", sheet_name="unresolved", dtype=str)
    hit = un[(un["row_id"] == rows.loc[u, "row_id"]) & (un["field"] == "n_samples")]
    assert len(hit) == 1
    assert "11 in abstract" in hit.iloc[0]["note"] and "count unclear" in hit.iloc[0]["note"]
