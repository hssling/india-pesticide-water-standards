"""Phase 2 Task 4: the agency-report register (DEV-5)."""
from pathlib import Path

import fitz
import pandas as pd
import pytest

from pws.lit import reports

ROOT = Path(__file__).resolve().parents[2]
YAML = ROOT / "data" / "search" / "measured_water.yaml"


def pdf(pages):
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_textbox(fitz.Rect(36, 36, 560, 800), text, fontsize=8)
    data = doc.tobytes()
    doc.close()
    return data


def test_text_layer():
    words = "groundwater quality results " * 12            # about 330 characters
    assert reports.has_text_layer(pdf([words, words])) == (2, 2, True)
    assert reports.has_text_layer(pdf([""])) == (1, 0, False)
    assert reports.has_text_layer(pdf([words, words, words, words, ""])) == (5, 4, True)   # 80% exactly
    assert reports.has_text_layer(pdf([words, words, "", ""])) == (4, 2, False)


def test_pesticide_terms():
    found = reports.pesticide_terms("Residues of chlorpyrifos and Organochlorines were found", YAML)
    assert "chlorpyrifos" in found and "organochlorine*" in found
    assert "pesticide*" in reports.pesticide_terms("pesticides in wells", YAML)
    assert reports.pesticide_terms("DDTX and fluoride only", YAML) == []
    assert "2,4-D" in reports.pesticide_terms("the herbicide 2,4-D was measured", YAML)


def _row(key="report:cgwb-2019-yearbook", decision="full_text", sha="a" * 64):
    return {"key": key, "source": "CGWB", "title": "Ground water year book", "year": "2019", "url": "https://cgwb.gov.in/x.pdf",
            "sha256": sha, "pages": "10", "text_pages": "10", "pesticide_terms_found": "pesticide*",
            "decision": decision, "note": ""}


def test_validate_register():
    reports.validate_register(pd.DataFrame([_row(), _row("report:cpcb-2020", "not_digital", "")]))
    with pytest.raises(ValueError, match="duplicate"):
        reports.validate_register(pd.DataFrame([_row(), _row()]))
    with pytest.raises(ValueError, match="sha256"):
        reports.validate_register(pd.DataFrame([_row(sha="")]))
    with pytest.raises(ValueError, match="decision"):
        reports.validate_register(pd.DataFrame([_row(decision="maybe")]))
    with pytest.raises(ValueError, match="report:"):
        reports.validate_register(pd.DataFrame([_row(key="cgwb-2019")]))
    with pytest.raises(ValueError, match="column"):
        reports.validate_register(pd.DataFrame([_row()]).drop(columns="note"))
    assert reports.REPORT_COLUMNS[-2:] == ("decision", "note")
    assert reports.DECISIONS == ("full_text", "not_digital", "no_pesticide_results", "not_retrieved")


def test_assess_decides_by_code(tmp_path):
    words = "groundwater pesticide residues of lindane " * 10
    (tmp_path / "good.pdf").write_bytes(pdf([words, words]))
    (tmp_path / "scan.pdf").write_bytes(pdf(["", ""]))
    (tmp_path / "metals.pdf").write_bytes(pdf(["arsenic and fluoride levels " * 15]))
    reg = pd.DataFrame([{**_row("report:good"), "sha256": ""}, {**_row("report:scan"), "sha256": ""},
                        {**_row("report:metals"), "sha256": ""}, {**_row("report:gone"), "sha256": ""}])
    out = reports.assess(reg, tmp_path, YAML).set_index("key")
    assert out.loc["report:good", "decision"] == "full_text" and len(out.loc["report:good", "sha256"]) == 64
    assert out.loc["report:scan", "decision"] == "not_digital"
    assert out.loc["report:metals", "decision"] == "no_pesticide_results"
    assert out.loc["report:gone", "decision"] == "not_retrieved"
    reports.validate_register(out.reset_index())


def test_a_file_that_is_not_a_pdf_is_not_retrieved(tmp_path):
    # an agency address that now serves a web page instead of the report (seen on cpcb.nic.in, 18 Dec 2026)
    (tmp_path / "page.pdf").write_bytes(b"<!DOCTYPE html><html><body>moved</body></html>")
    (tmp_path / "empty.pdf").write_bytes(b"")
    reg = pd.DataFrame([{**_row("report:page"), "sha256": ""}, {**_row("report:empty"), "sha256": ""}])
    out = reports.assess(reg, tmp_path, YAML).set_index("key")
    assert out.loc["report:page", "decision"] == "not_retrieved" and "not a PDF" in out.loc["report:page", "note"]
    assert out.loc["report:empty", "decision"] == "not_retrieved"


def test_a_pdf_with_leading_whitespace_is_read(tmp_path):
    words = "groundwater pesticide residues of lindane " * 10
    (tmp_path / "lead.pdf").write_bytes(b"\r\n" + pdf([words, words]))
    reg = pd.DataFrame([{**_row("report:lead"), "sha256": ""}])
    assert reports.assess(reg, tmp_path, YAML).iloc[0]["decision"] == "full_text"
