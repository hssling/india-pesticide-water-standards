"""Phase 2 Task 9: full-text replies are parsed strictly, rows are checked, and two readings are reconciled on
code-normalised keys."""
import pandas as pd
import pytest

from pws.lit import ft
from pws.lit.extract_schema import EXTRACTION_FIELDS

HEADER = ",".join(EXTRACTION_FIELDS)


def row(**kw):
    base = dict(study_id="pmid:1", pmid_or_doi="1", state="Punjab", district="Bathinda", sampling_start="2015",
                sampling_end="2016", water_type="tap", n_samples="20", analytes_tested="3", analyte_reported="lindane",
                lod_value="0.01", lod_unit="ug/L", detected="yes", detection_frequency="40", central_value="",
                central_type="", max_value="0.2", value_unit="ug/L", per_sample_counts_above_0_1="",
                appraisal_sampling="yes", appraisal_lod="yes", appraisal_qaqc="no", appraisal_units="yes")
    base.update(kw)
    return base


def reply(decision="include", reason="", rows=()):
    lines = ["DECISION", "key,decision,reason", f"pmid:1,{decision},{reason}", "", "ROWS", HEADER]
    for r in rows:
        lines.append(",".join(f'"{r[c]}"' if "," in str(r[c]) else str(r[c]) for c in EXTRACTION_FIELDS))
    return "\n".join(lines) + "\n"


def frame(*rows):
    return pd.DataFrame(list(rows), columns=list(EXTRACTION_FIELDS))


def test_parse_reply_reads_both_blocks():
    decision, rows = ft.parse_reply(reply(rows=[row(), row(analyte_reported="p,p'-DDE")]))
    assert decision == {"key": "pmid:1", "decision": "include", "reason": ""}
    assert rows["analyte_reported"].tolist() == ["lindane", "p,p'-DDE"]
    fenced = "```\n" + reply(rows=[row()]).replace("ROWS", "```\n```\nROWS") + "```\n"
    assert len(ft.parse_reply(fenced)[1]) == 1                           # code fences around the blocks are tolerated


def test_parse_reply_columns():
    text = reply(rows=[row()]).replace(",lod_unit", "")
    with pytest.raises(ValueError, match="columns"):
        ft.parse_reply(text)


def test_reason_code_enforced():
    with pytest.raises(ValueError, match="reason"):
        ft.parse_reply(reply("exclude", "not relevant"))
    decision, rows = ft.parse_reply(reply("exclude", "review: a 2020 review"))
    assert decision["decision"] == "exclude" and rows.empty
    with pytest.raises(ValueError, match="block"):
        ft.parse_reply("ROWS\n" + HEADER + "\n")


def test_state_of():
    assert ft.state_of("Orissa") == "Odisha" and ft.state_of("odisha") == "Odisha"
    assert ft.state_of("Jammu and Kashmir") == "Jammu & Kashmir" and ft.state_of("NCT of Delhi") == "Delhi"
    assert ft.state_of("Pondicherry") == "Puducherry" and ft.state_of("Uttaranchal") == "Uttarakhand"
    assert ft.state_of("Atlantis") is None and ft.state_of("multiple") == "multiple"


def test_multi_state_cell_refused():
    problems = ft.validate_rows(frame(row(state="Punjab; Haryana")))
    assert len(problems) == 1 and "Punjab; Haryana" in problems[0]
    assert ft.validate_rows(frame(row(state="Orissa"))) == []
    assert ft.validate_rows(frame(row(state="Andaman and Nicobar Islands"))) == []
    assert ft.validate_rows(frame(row(state="multiple", district="Punjab: Bathinda; Haryana: Sirsa"))) == []
    assert "Atlantis" in ft.validate_rows(frame(row(state="Atlantis")))[0]


def test_other_row_problems():
    assert "water" in ft.validate_rows(frame(row(water_type="sea")))[0]
    assert "twice" in ft.validate_rows(frame(row(), row(analyte_reported="Lindane ")))[0]
    assert ft.validate_rows(frame(row(), row(analyte_reported="aldrin"))) == []


def test_include_with_no_rows_is_a_problem():
    assert ft.include_problems({"decision": "include"}, frame()) == ["an included paper has no rows"]
    assert ft.include_problems({"decision": "exclude"}, frame()) == []


def test_spelling_is_not_disagreement():
    one = frame(row(state="Orissa", water_type="tap water", analyte_reported="γ-HCH", max_value="0.2"))
    two = frame(row(state="Odisha", water_type="tap", analyte_reported="gamma-HCH", max_value="0.20"))
    out = ft.reconcile_paper({"decision": "include", "reason": ""}, one, {"decision": "include", "reason": ""}, two)
    assert out["status"] == "agreed_include" and len(out["agreed_rows"]) == 1 and out["disagreements"].empty
    assert out["agreed_rows"].iloc[0]["k_state"] == "Odisha"


def test_value_disagreement_routes():
    one, two = frame(row(max_value="0.2")), frame(row(max_value="2.0"))
    out = ft.reconcile_paper({"decision": "include", "reason": ""}, one, {"decision": "include", "reason": ""}, two)
    assert out["status"] == "adjudicate" and len(out["disagreements"]) == 1


def test_one_sided_row_routes():
    one, two = frame(row()), frame(row(), row(analyte_reported="aldrin"))
    out = ft.reconcile_paper({"decision": "include", "reason": ""}, one, {"decision": "include", "reason": ""}, two)
    assert out["status"] == "adjudicate" and len(out["agreed_rows"]) == 1


def test_reason_disagreement_routes():
    ex = lambda r: {"decision": "exclude", "reason": r}  # noqa: E731
    out = ft.reconcile_paper(ex("not_india"), frame(), ex("review: x"), frame())
    assert out["status"] == "adjudicate"
    out = ft.reconcile_paper(ex("not_india"), frame(), ex("Not_India (samples from Nepal)"), frame())
    assert out["status"] == "agreed_exclude" and out["reason"] == "not_india"


def test_row_id():
    rows = ft.norm_keys(frame(row(state="Orissa", analyte_reported="γ-HCH")))
    assert ft.row_ids(rows).tolist() == ["pmid:1|Odisha|tap|gamma-hch"]
