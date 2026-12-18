"""Phase 2 Task 9: full-text batches, strict collection, adjudication files and the merge."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from pws.lit.extract_schema import EXTRACTION_FIELDS

ROOT = Path(__file__).resolve().parents[2]
HEADER = ",".join(EXTRACTION_FIELDS)


def runner():
    spec = importlib.util.spec_from_file_location("ft18", ROOT / "src" / "18_ft_batches.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def row(key, **kw):
    base = dict(study_id=key, pmid_or_doi="", state="Punjab", district="", sampling_start="2015", sampling_end="2015",
                water_type="tap", n_samples="20", analytes_tested="1", analyte_reported="lindane", lod_value="0.01",
                lod_unit="ug/L", detected="yes", detection_frequency="40", central_value="", central_type="",
                max_value="0.2", value_unit="ug/L", per_sample_counts_above_0_1="", appraisal_sampling="yes",
                appraisal_lod="yes", appraisal_qaqc="no", appraisal_units="yes")
    base.update(kw)
    return ",".join(str(base[c]) for c in EXTRACTION_FIELDS)


def reply(key, decision="include", reason="", rows=()):
    return "\n".join(["DECISION", "key,decision,reason", f"{key},{decision},{reason}", "", "ROWS", HEADER, *rows]) + "\n"


def setup(root):
    for d in ("data/lit/screening", "data/lit/search", "data/lit/fulltext", "data_raw/lit/fulltext"):
        (root / d).mkdir(parents=True)
    keys = ["pmid:1", "pmid:2", "pmid:3", "pmid:4"]
    pd.DataFrame({"key": keys, "set": "search", "id": ["T1", "T2", "T3", "T4"], "route": "full_text"}).to_csv(
        root / "data/lit/screening/ta_routes.csv", index=False)
    pd.DataFrame({"key": keys, "source": ["epmc_oa", "epmc_oa", "pmc", "not_obtained"],
                  "chars": ["900", "900", "900", "0"]}).to_csv(root / "data/lit/fulltext/status.csv", index=False)
    for k in keys[:3]:
        (root / "data_raw/lit/fulltext" / f"{k.replace(':', '_')}.txt").write_text(f"text of {k}", encoding="utf-8")


def answer(root, pass_name, replies):
    folder = root / "data_raw/lit/extraction/batches/search" / pass_name
    ids = pd.read_csv(root / "data_raw/lit/extraction/batches/search/ids.csv", dtype=str).set_index("key")["id"]
    for key, text in replies.items():
        (folder / f"{ids[key]}.reply.md").write_text(text, encoding="utf-8")


def test_write_skips_not_obtained(tmp_path):
    setup(tmp_path)
    runner().main(["write"], root=tmp_path)
    p1 = tmp_path / "data_raw/lit/extraction/batches/search/pass1"
    files = sorted(p.name for p in p1.glob("*.md"))
    assert files == ["F0001.md", "F0002.md", "F0003.md"]
    assert "COLUMNS" in (p1 / "F0001.md").read_text(encoding="utf-8")       # the frozen prompt heads each file
    assert "text of pmid:1" in (p1 / "F0001.md").read_text(encoding="utf-8")


def test_collect_missing_paper_raises(tmp_path):
    setup(tmp_path)
    runner().main(["write"], root=tmp_path)
    good = {"pmid:1": reply("pmid:1", rows=[row("pmid:1")]), "pmid:2": reply("pmid:2", "exclude", "review"),
            "pmid:3": reply("pmid:3", "exclude", "not_india")}
    answer(tmp_path, "pass1", good)
    answer(tmp_path, "pass2", {k: v for k, v in good.items() if k != "pmid:3"})
    with pytest.raises(ValueError, match="pass2.*F0003"):
        runner().main(["collect"], root=tmp_path)


def test_problem_rows_listed_for_redo(tmp_path):
    setup(tmp_path)
    runner().main(["write"], root=tmp_path)
    good = {"pmid:1": reply("pmid:1", rows=[row("pmid:1")]), "pmid:2": reply("pmid:2", "exclude", "review"),
            "pmid:3": reply("pmid:3", "exclude", "not_india")}
    answer(tmp_path, "pass1", good)
    answer(tmp_path, "pass2", {**good, "pmid:1": reply("pmid:1", rows=[row("pmid:1", state='"Punjab; Haryana"')])})
    assert runner().main(["collect"], root=tmp_path) == 4
    redo = (tmp_path / "data_raw/lit/extraction/batches/search/redo.txt").read_text(encoding="utf-8")
    assert "pass2" in redo and "F0001" in redo
    assert not (tmp_path / "data/lit/extraction/rows.csv").exists()


def test_collect_adjudicate_merge(tmp_path):
    setup(tmp_path)
    m = runner()
    m.main(["write"], root=tmp_path)
    answer(tmp_path, "pass1", {"pmid:1": reply("pmid:1", rows=[row("pmid:1")]),
                               "pmid:2": reply("pmid:2", rows=[row("pmid:2", max_value="0.2")]),
                               "pmid:3": reply("pmid:3", "exclude", "not_india")})
    answer(tmp_path, "pass2", {"pmid:1": reply("pmid:1", rows=[row("pmid:1", state="punjab", water_type="tap water")]),
                               "pmid:2": reply("pmid:2", rows=[row("pmid:2", max_value="2.0")]),
                               "pmid:3": reply("pmid:3", "exclude", "review")})
    assert m.main(["collect"], root=tmp_path) == 0
    dec = pd.read_csv(tmp_path / "data/lit/extraction/ft_decisions.csv", dtype=str, keep_default_na=False).set_index("key")
    assert dec.loc["pmid:1", "status"] == "agreed_include" and dec.loc["pmid:1", "final_decision"] == "include"
    assert dec.loc["pmid:2", "status"] == "adjudicate" and dec.loc["pmid:2", "final_decision"] == ""
    assert dec.loc["pmid:3", "status"] == "adjudicate"
    assert dec.loc["pmid:4", "final_reason"] == "full_text_not_retrieved"
    rows = pd.read_csv(tmp_path / "data/lit/extraction/rows.csv", dtype=str, keep_default_na=False)
    assert rows["row_id"].tolist() == ["pmid:1|Punjab|tap|lindane"]
    adj = tmp_path / "data_raw/lit/extraction/adjudication/search"
    assert sorted(p.name for p in adj.glob("*.md")) == ["F0002.md", "F0003.md"]
    (adj / "F0002.reply.md").write_text(reply("pmid:2", rows=[row("pmid:2", max_value="2.0")]) +
                                        "\nNOTES\nfield,row,note\nmax_value,lindane,Table 2 gives 2.0\n", encoding="utf-8")
    (adj / "F0003.reply.md").write_text(reply("pmid:3", "exclude", "not_india"), encoding="utf-8")
    m.main(["adjudicated"], root=tmp_path)
    dec = pd.read_csv(tmp_path / "data/lit/extraction/ft_decisions.csv", dtype=str, keep_default_na=False).set_index("key")
    assert dec.loc["pmid:2", "final_decision"] == "include" and dec.loc["pmid:3", "final_reason"] == "not_india"
    rows = pd.read_csv(tmp_path / "data/lit/extraction/rows.csv", dtype=str, keep_default_na=False).set_index("row_id")
    assert rows.loc["pmid:2|Punjab|tap|lindane", "max_value"] == "2.0"
    assert rows.loc["pmid:2|Punjab|tap|lindane", "settled_by"] == "adjudicator"
    notes = pd.read_csv(tmp_path / "data/lit/extraction/adjudication.csv", dtype=str)
    assert notes.iloc[0]["note"] == "Table 2 gives 2.0"


def test_agency_reports_join_the_search_set(tmp_path):
    setup(tmp_path)
    pd.DataFrame({"key": ["report:cgwb1", "report:cpcb1"], "decision": ["full_text", "not_retrieved"]}).to_csv(
        tmp_path / "data/lit/search/agency_reports.csv", index=False)
    status = pd.read_csv(tmp_path / "data/lit/fulltext/status.csv", dtype=str)
    pd.concat([status, pd.DataFrame({"key": ["report:cgwb1"], "source": ["agency_pdf"], "chars": ["500"]})]).to_csv(
        tmp_path / "data/lit/fulltext/status.csv", index=False)
    (tmp_path / "data_raw/lit/fulltext/report_cgwb1.txt").write_text("report text", encoding="utf-8")
    runner().main(["write"], root=tmp_path)
    ids = pd.read_csv(tmp_path / "data_raw/lit/extraction/batches/search/ids.csv", dtype=str)
    assert ids["key"].tolist() == ["pmid:1", "pmid:2", "pmid:3", "report:cgwb1"]


def test_write_is_append_only(tmp_path):
    """A paper whose text arrives later (DEV-8) gets the next id; earlier ids and replies are kept, even when the late
    paper comes earlier in the candidate order."""
    setup(tmp_path)
    status = pd.read_csv(tmp_path / "data/lit/fulltext/status.csv", dtype=str)
    status.loc[status["key"] == "pmid:2", ["source", "chars"]] = ["not_obtained", "0"]
    status.to_csv(tmp_path / "data/lit/fulltext/status.csv", index=False)
    m = runner()
    m.main(["write"], root=tmp_path)
    p1 = tmp_path / "data_raw/lit/extraction/batches/search/pass1"
    (p1 / "F0002.reply.md").write_text("kept", encoding="utf-8")         # pmid:3's reply
    status.loc[status["key"] == "pmid:2", ["source", "chars"]] = ["author_pdf", "700"]
    status.to_csv(tmp_path / "data/lit/fulltext/status.csv", index=False)
    (tmp_path / "data_raw/lit/fulltext/pmid_2.txt").write_text("late text", encoding="utf-8")
    m.main(["write"], root=tmp_path)
    ids = pd.read_csv(tmp_path / "data_raw/lit/extraction/batches/search/ids.csv", dtype=str)
    assert ids.values.tolist() == [["F0001", "pmid:1"], ["F0002", "pmid:3"], ["F0003", "pmid:2"]]
    assert (p1 / "F0002.reply.md").read_text(encoding="utf-8") == "kept"
    assert "late text" in (p1 / "F0003.md").read_text(encoding="utf-8")
    assert "text of pmid:3" in (p1 / "F0002.md").read_text(encoding="utf-8")
