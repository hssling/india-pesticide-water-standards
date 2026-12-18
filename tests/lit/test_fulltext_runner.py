"""Phase 2 Task 8: full-text retrieval for the papers going to full text and the qualifying agency reports."""
import importlib.util
from pathlib import Path

import fitz
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def runner():
    spec = importlib.util.spec_from_file_location("f17", ROOT / "src" / "17_fulltext.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def setup(root, words="pesticide residues of lindane in groundwater " * 20):
    for d in ("data/lit/screening", "data/lit/search", "data_raw/lit/reports"):
        (root / d).mkdir(parents=True)
    pd.DataFrame({"key": ["pmid:1", "pmid:2"], "set": "search", "id": ["T1", "T2"],
                  "route": ["full_text", "full_text"]}).to_csv(root / "data/lit/screening/ta_routes.csv", index=False)
    pd.DataFrame({"key": ["pmid:1", "pmid:2", "report:cgwb-x"], "origin": ["search", "search", "report"],
                  "pmid": ["1", "2", ""], "doi": ["", "", ""], "pmcid": ["PMC1", "", ""]}).to_csv(
        root / "data/lit/search/records.csv", index=False)
    pd.DataFrame({"key": ["report:cgwb-x"], "decision": ["full_text"]}).to_csv(
        root / "data/lit/search/agency_reports.csv", index=False)
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(36, 36, 560, 800), words, fontsize=8)
    (root / "data_raw/lit/reports/cgwb-x.pdf").write_bytes(doc.tobytes())


def fake_fetch(record, get, author_dir=None, get_bytes=None, oa_dir=None):
    assert author_dir is None                                  # open sources only
    return ("full text of 1 " * 50, "epmc_oa") if record["key"] == "pmid:1" else (None, "not_obtained")


def test_status_written_and_report_read(tmp_path, monkeypatch):
    setup(tmp_path)
    m = runner()
    monkeypatch.setattr(m, "fetch", fake_fetch)
    status = m.run(root=tmp_path, retracted=set())
    s = status.set_index("key")
    assert s.loc["pmid:1", "source"] == "epmc_oa" and int(s.loc["pmid:1", "chars"]) > 0
    assert s.loc["pmid:2", "source"] == "not_obtained" and int(s.loc["pmid:2", "chars"]) == 0
    assert s.loc["report:cgwb-x", "source"] == "agency_pdf"
    assert "lindane" in (tmp_path / "data_raw/lit/fulltext/report_cgwb-x.txt").read_text(encoding="utf-8")
    on_disk = pd.read_csv(tmp_path / "data/lit/fulltext/status.csv", dtype=str)
    assert len(on_disk) == 3


def test_retracted_not_fetched(tmp_path, monkeypatch):
    setup(tmp_path)
    m = runner()
    monkeypatch.setattr(m, "fetch", fake_fetch)
    status = m.run(root=tmp_path, retracted={"pmid:1"})
    assert "pmid:1" not in set(status["key"])
