"""Phase 2 Task 11: the study table, duplicate populations and verification with adjudicated corrections."""
import importlib.util
from pathlib import Path

import pandas as pd

from pws.lit.extract_schema import EXTRACTION_FIELDS
from pws.lit.studies import duplicate_candidates, keep_one, study_table

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), ROOT / "src" / name)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def row(key, **kw):
    base = {f: "" for f in EXTRACTION_FIELDS}
    base.update(study_id=key, state="Punjab", sampling_start="2015", sampling_end="2016", water_type="tap",
                n_samples="10", analytes_tested="5", analyte_reported="lindane", detected="yes", max_value="0.2",
                value_unit="ug/L", lod_value="0.01", lod_unit="ug/L")
    base.update(kw)
    return base


def test_study_table_sums_samples():
    rows = pd.DataFrame([row("pmid:1", state="Punjab", n_samples="10"), row("pmid:1", state="Haryana", n_samples="15"),
                         row("pmid:1", state="Haryana", n_samples="15", analyte_reported="endosulfan")])
    records = pd.DataFrame({"key": ["pmid:1"], "year": ["2018"], "authors": ["Sharma;Singh"]})
    t = study_table(rows, records).set_index("study_id")
    assert t.loc["pmid:1", "n_samples"] == 25 and t.loc["pmid:1", "states"] == "Haryana;Punjab"
    assert t.loc["pmid:1", "authors"] == "Sharma;Singh" and t.loc["pmid:1", "era"] == "2015-"


def table(**studies):
    return pd.DataFrame([{"study_id": k, "states": v[0], "districts": v[1], "authors": v[2], "sampling_start": v[3],
                          "sampling_end": v[4]} for k, v in studies.items()])


def test_duplicate_candidates():
    pair = duplicate_candidates(table(a=("Punjab", "", "Sharma;Rao", 2010, 2012), b=("Punjab", "", "Rao", 2012, 2013)))
    assert len(pair) == 1 and set(pair.iloc[0][["study_a", "study_b"]]) == {"a", "b"}
    assert "Rao" in pair.iloc[0]["why"]
    none = duplicate_candidates(table(a=("Punjab", "Ludhiana", "Sharma", 2010, 2012),
                                      b=("Punjab", "Bathinda", "Rao", 2011, 2013)))
    assert none.empty
    apart = duplicate_candidates(table(a=("Punjab", "Ludhiana", "Rao", 2001, 2003), b=("Punjab", "Ludhiana", "Rao", 2010, 2011)))
    assert apart.empty


def test_keep_one_order():
    g = pd.DataFrame({"study_id": ["x", "y"], "analytes_tested": [10, 20], "n_samples": [20, 5], "pub_year": [2015, 2012]})
    assert keep_one(g) == "x"
    tie = pd.DataFrame({"study_id": ["x", "y"], "analytes_tested": [10, 20], "n_samples": [10, 5], "pub_year": [2015, 2012]})
    assert keep_one(tie) == "y"


# ---- 21_verify -------------------------------------------------------------------------------------------------------

def verify_setup(root):
    for d in ("data/lit/extraction", "data_raw/lit/fulltext"):
        (root / d).mkdir(parents=True)
    r = row("pmid:1")
    rows = pd.DataFrame([{**r, "row_id": "pmid:1|Punjab|tap|lindane", "key": "pmid:1", "set": "search",
                          "settled_by": "readers"}])
    rows.to_csv(root / "data/lit/extraction/rows.csv", index=False)
    pd.DataFrame({"key": ["pmid:1"], "set": ["search"], "final_decision": ["include"], "final_reason": [""]}).to_csv(
        root / "data/lit/extraction/ft_decisions.csv", index=False)
    (root / "data_raw/lit/fulltext/pmid_1.txt").write_text("the paper", encoding="utf-8")
    return r


def verifier_reply(root, r, extra="", **changes):
    m = load("21_verify.py")
    fields = m.FIELDS
    lines = ["row_id,field,value"]
    for f in fields:
        value = changes.get(f, r[f]) or "NR"
        lines.append(f"pmid:1|Punjab|tap|lindane,{f},{value}")
    folder = root / "data_raw/lit/verification/batches"
    ids = pd.read_csv(folder / "ids.csv", dtype=str)
    (folder / f"{ids.iloc[0]['id']}.reply.csv").write_text("\n".join(lines) + extra + "\n", encoding="utf-8")
    return m


def test_verify_missing_row_not_added(tmp_path):
    r = verify_setup(tmp_path)
    load("21_verify.py").main(["write"], root=tmp_path)
    before = (tmp_path / "data/lit/extraction/rows.csv").read_text(encoding="utf-8")
    m = verifier_reply(tmp_path, r, extra="\nmissing,analyte_reported,\"endosulfan, Punjab, tap\"\npmid:9|X|tap|ddt,max_value,1")
    m.main(["collect"], root=tmp_path)
    todo = pd.read_csv(tmp_path / "data/lit/verification/to_adjudicate.csv", dtype=str, keep_default_na=False)
    assert set(todo["row_id"]) == {"missing", "pmid:9|X|tap|ddt"}
    assert (tmp_path / "data/lit/extraction/rows.csv").read_text(encoding="utf-8") == before
    assert any((tmp_path / "data_raw/lit/verification/adjudication").glob("*.md"))


def test_corrections_logged(tmp_path):
    r = verify_setup(tmp_path)
    load("21_verify.py").main(["write"], root=tmp_path)
    m = verifier_reply(tmp_path, r, max_value="2.0")
    m.main(["collect"], root=tmp_path)
    adj = tmp_path / "data_raw/lit/verification/adjudication"
    (adj / "V0001.reply.md").write_text("VALUES\nrow_id,field,value,note\npmid:1|Punjab|tap|lindane,max_value,2.0,Table 2\n",
                                        encoding="utf-8")
    m.main(["collect", "--adjudicated"], root=tmp_path)
    corr = pd.read_csv(tmp_path / "data/lit/verification/corrections.csv", dtype=str)
    assert len(corr) == 1 and corr.iloc[0][["field", "before", "after", "by"]].tolist() == ["max_value", "0.2", "2.0",
                                                                                             "adjudicator"]
    rows = pd.read_csv(tmp_path / "data/lit/extraction/rows.csv", dtype=str)
    assert rows.iloc[0]["max_value"] == "2.0"


def test_verify_agreement_needs_no_adjudication(tmp_path):
    r = verify_setup(tmp_path)
    load("21_verify.py").main(["write"], root=tmp_path)
    m = verifier_reply(tmp_path, r, max_value="0.20")
    m.main(["collect"], root=tmp_path)
    todo = pd.read_csv(tmp_path / "data/lit/verification/to_adjudicate.csv", dtype=str)
    assert todo.empty


def studies_setup(root):
    for d in ("data/lit/extraction", "data/lit/search", "data_raw/lit/fulltext"):
        (root / d).mkdir(parents=True)
    rows = [row("pmid:1", n_samples="30", district="Ludhiana"), row("pmid:2", n_samples="10", district="Ludhiana"),
            row("pmid:3", sampling_start="1996", sampling_end="1998")]
    frame = pd.DataFrame(rows)
    frame["row_id"] = frame["study_id"] + "|Punjab|tap|lindane"
    frame["key"], frame["set"], frame["settled_by"] = frame["study_id"], "search", "readers"
    frame.to_csv(root / "data/lit/extraction/rows.csv", index=False)
    keys = ["pmid:1", "pmid:2", "pmid:3"]
    pd.DataFrame({"key": keys, "set": "search", "id": ["F1", "F2", "F3"], "status": "agreed_include",
                  "final_decision": "include", "final_reason": "", "settled_by": "readers"}).to_csv(
        root / "data/lit/extraction/ft_decisions.csv", index=False)
    pd.DataFrame({"key": keys, "year": ["2018", "2017", "2000"], "authors": ["A", "B", "C"]}).to_csv(
        root / "data/lit/search/records.csv", index=False)
    for k in keys:
        (root / "data_raw/lit/fulltext" / f"{k.replace(':', '_')}.txt").write_text("text", encoding="utf-8")


def test_studies_before_2000_and_duplicates(tmp_path):
    studies_setup(tmp_path)
    m = load("20_studies.py")
    m.main([], root=tmp_path)
    before = pd.read_csv(tmp_path / "outputs/lit/before_2000.csv", dtype=str)
    assert before["study_id"].tolist() == ["pmid:3"]
    dup = pd.read_csv(tmp_path / "data/lit/extraction/duplicates.csv", dtype=str, keep_default_na=False)
    assert dup[["study_a", "study_b"]].values.tolist() == [["pmid:1", "pmid:2"]]
    pair = dup.iloc[0]["pair_id"]
    (tmp_path / f"data_raw/lit/extraction/duplicates/{pair}.reply.md").write_text(
        "SAME_SAMPLES\nstudy_a,study_b,same_samples,note\npmid:1,pmid:2,yes,same wells and dates\n", encoding="utf-8")
    m.main(["--answers"], root=tmp_path)
    dec = pd.read_csv(tmp_path / "data/lit/extraction/ft_decisions.csv", dtype=str, keep_default_na=False).set_index("key")
    assert dec.loc["pmid:2", "final_reason"] == "duplicate_population" and dec.loc["pmid:1", "final_decision"] == "include"
    assert dec.loc["pmid:3", "final_reason"] == "before_2000"
    studies = pd.read_csv(tmp_path / "data/lit/extraction/studies.csv", dtype=str)
    assert studies["study_id"].tolist() == ["pmid:1"]


def test_formatting_and_moot_units_need_no_adjudication(tmp_path):
    """Task 12: a date with a month, a unit spelt differently, or a unit on a row with no value never reaches the
    adjudicator; a unit missing beside a value does."""
    r = verify_setup(tmp_path)
    load("21_verify.py").main(["write"], root=tmp_path)
    m = verifier_reply(tmp_path, r, sampling_start="2015-03", lod_unit="µg/L")
    m.main(["collect"], root=tmp_path)
    todo = pd.read_csv(tmp_path / "data/lit/verification/to_adjudicate.csv", dtype=str)
    assert todo.empty


def test_unit_beside_a_value_still_adjudicated_but_moot_unit_not(tmp_path):
    r = verify_setup(tmp_path)
    rows_path = tmp_path / "data/lit/extraction/rows.csv"
    rows = pd.read_csv(rows_path, dtype=str, keep_default_na=False)
    rows.loc[0, ["value_unit", "max_value", "detected"]] = ["", "", "no"]
    rows.to_csv(rows_path, index=False)
    load("21_verify.py").main(["write"], root=tmp_path)
    m = verifier_reply(tmp_path, {**r, "value_unit": "", "max_value": "", "detected": "no"}, value_unit="µg/L")
    m.main(["collect"], root=tmp_path)
    assert pd.read_csv(tmp_path / "data/lit/verification/to_adjudicate.csv", dtype=str).empty
    rows.loc[0, ["max_value", "detected"]] = ["0.2", "yes"]
    rows.to_csv(rows_path, index=False)
    load("21_verify.py").main(["write"], root=tmp_path)
    m = verifier_reply(tmp_path, {**r, "value_unit": ""}, value_unit="µg/L")
    m.main(["collect"], root=tmp_path)
    todo = pd.read_csv(tmp_path / "data/lit/verification/to_adjudicate.csv", dtype=str)
    assert todo["field"].tolist() == ["value_unit"]
