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


def test_author_pdfs_used_only_when_given(tmp_path, monkeypatch):
    """DEV-8: the author's PDFs are read only when the folder is passed; open sources stay first."""
    setup(tmp_path)
    m = runner()
    seen = []

    def fetch(record, get, author_dir=None, get_bytes=None, oa_dir=None):
        seen.append(author_dir)
        if author_dir is not None and record["key"] == "pmid:2":
            return "author text " * 50, "author_pdf"
        return ("full text of 1 " * 50, "epmc_oa") if record["key"] == "pmid:1" else (None, "not_obtained")
    monkeypatch.setattr(m, "fetch", fetch)
    m.run(root=tmp_path, retracted=set())
    assert seen == [None, None]
    folder = tmp_path / "data_raw/lit/author_pdfs"
    folder.mkdir(parents=True)
    seen.clear()
    s = m.run(root=tmp_path, retracted=set(), author_dir=folder).set_index("key")
    assert seen == [folder]                                    # pmid:1 already obtained: not fetched again
    assert s.loc["pmid:2", "source"] == "author_pdf" and s.loc["pmid:1", "source"] == "epmc_oa"


def test_scanned_pages_are_ocred(monkeypatch):
    """A page with no text layer (a scan) is read by OCR; a page with text is not."""
    import fitz
    from pws.lit import fulltext
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Organochlorine residues in Jaipur drinking water " * 4)
    scan = doc.new_page()
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 50, 50), False)
    pix.clear_with(200)
    scan.insert_image(scan.rect, pixmap=pix)
    data = doc.tobytes()
    calls = []
    monkeypatch.setattr(fulltext, "_ocr_page", lambda page: calls.append(page.number) or "OCR TEXT lindane 0.5 ug/L")
    text = fulltext._pdf_text(data)
    assert "Jaipur drinking water" in text
    assert "OCR TEXT lindane" in text
    assert calls == [1]
