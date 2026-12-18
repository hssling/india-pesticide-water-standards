"""Phase 2, step 14: assess the agency reports listed for the hand search (plan v0.2; DEV-5).

Run: PYTHONPATH=src C:/Python314/python.exe src/14_reports.py
Reads data/lit/search/agency_reports.csv (the controller lists key, source, title, year, url) and the PDFs saved under
data_raw/lit/reports/<key without 'report:'>.pdf; fills sha256, pages, text_pages, pesticide_terms_found and decision by
code (`pws.lit.reports.assess`), validates, writes the register back, and appends every `full_text` report to
data/lit/search/records.csv with origin = report (once: a key already in the pool is not added again).
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.reports import assess, validate_register  # noqa: E402

REGISTER = ROOT / "data" / "lit" / "search" / "agency_reports.csv"
POOL = ROOT / "data" / "lit" / "search" / "records.csv"


def main(root=ROOT):
    register = root / "data" / "lit" / "search" / "agency_reports.csv"
    pool_path = root / "data" / "lit" / "search" / "records.csv"
    listed = pd.read_csv(register, dtype=str, keep_default_na=False)
    out = assess(listed, root / "data_raw" / "lit" / "reports", ROOT / "data" / "search" / "measured_water.yaml")
    validate_register(out)
    out.to_csv(register, index=False)
    pool = pd.read_csv(pool_path, dtype=str, keep_default_na=False)
    new = out[out["decision"].eq("full_text") & ~out["key"].isin(pool["key"])]
    rows = pd.DataFrame({"key": new["key"], "origin": "report", "title": new["title"], "year": new["year"],
                         "journal": new["source"], "sources": "report"})
    pd.concat([pool, rows], ignore_index=True).fillna("").to_csv(pool_path, index=False)
    print(out["decision"].value_counts().to_string())
    return out


if __name__ == "__main__":
    main()
