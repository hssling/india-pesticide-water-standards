"""Phase 2, step 17: full text for every record routed to full text, and the qualifying agency reports (plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/17_fulltext.py [--author-pdfs data_raw/lit/author_pdfs]
     (live: Europe PMC, PMC, OpenAlex)
Open sources (Europe PMC XML, PMC, then an open PDF listed by OpenAlex,
downloaded through `pws.lit.safeget.get_bytes`, which refuses non-public addresses). An agency report is read from its saved
PDF (source agency_pdf). Retracted papers (`16_retractions.excluded_as_retracted`) are skipped. Writes the text to
data_raw/lit/fulltext/<key>.txt (git-ignored) and data/lit/fulltext/status.csv (key, source, chars). A record already
obtained in an earlier run is not fetched again. DEV-8: with --author-pdfs, a paper not obtained from an open source is
read from the PDF the author obtained through institutional access (source author_pdf). Adapted from study 27's src/06_fulltext.py at commit 5e8a479.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.fulltext import fetch  # noqa: E402


def text_path(root, key):
    return root / "data_raw" / "lit" / "fulltext" / f"{re.sub(r'[^A-Za-z0-9.-]+', '_', key)}.txt"


def _pdf_text(path):
    import fitz
    data = path.read_bytes().lstrip()
    with fitz.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def _retracted(root):
    spec = importlib.util.spec_from_file_location("r16", ROOT / "src" / "16_retractions.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.excluded_as_retracted(root)


def run(root=ROOT, retracted=None, get=None, get_bytes=None, author_dir=None):
    if get is None:
        from pws.lit.fetch import http_get as get
    if get_bytes is None:
        from pws.lit.safeget import get_bytes
    retracted = _retracted(root) if retracted is None else retracted
    routes = pd.read_csv(root / "data" / "lit" / "screening" / "ta_routes.csv", dtype=str, keep_default_na=False)
    pool = pd.read_csv(root / "data" / "lit" / "search" / "records.csv", dtype=str, keep_default_na=False).set_index("key")
    papers = [k for k in dict.fromkeys(routes.loc[routes["route"].eq("full_text"), "key"]) if not k.startswith("report:")]
    reg = root / "data" / "lit" / "search" / "agency_reports.csv"
    reports = []
    if reg.exists():
        table = pd.read_csv(reg, dtype=str, keep_default_na=False)
        reports = table.loc[table["decision"].eq("full_text"), "key"].tolist()
    status_path = root / "data" / "lit" / "fulltext" / "status.csv"
    done = {}
    if status_path.exists():
        old = pd.read_csv(status_path, dtype=str, keep_default_na=False)
        done = {r["key"]: r for r in old.to_dict("records") if r["source"] != "not_obtained"}
    rows = []
    for key in papers + reports:
        if key in retracted:
            continue
        if key in done and text_path(root, key).exists():
            rows.append(done[key])
            continue
        if key.startswith("report:"):
            text, source = _pdf_text(root / "data_raw" / "lit" / "reports" / f"{key.removeprefix('report:')}.pdf"), "agency_pdf"
        else:
            record = {"key": key, **{c: pool.at[key, c] for c in ("pmid", "doi", "pmcid") if c in pool.columns}}
            text, source = fetch(record, get, author_dir=author_dir, get_bytes=get_bytes,
                                 oa_dir=root / "data_raw" / "lit" / "fulltext" / "oa")
        if text:
            path = text_path(root, key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        rows.append({"key": key, "source": source, "chars": str(len(text or ""))})
    status = pd.DataFrame(rows, columns=["key", "source", "chars"])
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status.to_csv(status_path, index=False)
    return status


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="full text for the records routed to full text")
    parser.add_argument("--author-pdfs", default=None,
                        help="DEV-8: a folder of PDFs the author obtained through institutional access, named <key>.pdf "
                             "as in outputs/lit/fulltext_needed.csv (git-ignored: data_raw/lit/author_pdfs)")
    args = parser.parse_args()
    print(run(author_dir=Path(args.author_pdfs) if args.author_pdfs else None)["source"].value_counts().to_string())
