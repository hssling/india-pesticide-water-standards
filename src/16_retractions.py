"""Phase 2, step 16: the retraction check over every record routed to full text (plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/16_retractions.py YYYY-MM-DD   (live: PubMed and Crossref)
Reads data/lit/screening/ta_routes.csv (route full_text, every set) and data/lit/search/records.csv, checks each paper with
`pws.lit.retraction.check_all` and APPENDS a dated block to data/lit/retractions.csv (ids and verdicts only). One block per
date: a second run on the same date does nothing. `unreachable` is NOT a retraction and never removes a paper; only
`retracted` does (`excluded_as_retracted`). Agency reports have no PMID or DOI and are not checked.
Adapted from study 27's src/05_retractions.py at commit 5e8a479 (without its retry-in-place mode: a later date's block
re-checks everything).
"""
import datetime
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.retraction import COLUMNS, check_all  # noqa: E402


def _path(root):
    return root / "data" / "lit" / "retractions.csv"


def to_check(root):
    routes = pd.read_csv(root / "data" / "lit" / "screening" / "ta_routes.csv", dtype=str, keep_default_na=False)
    pool = pd.read_csv(root / "data" / "lit" / "search" / "records.csv", dtype=str, keep_default_na=False).set_index("key")
    keys = [k for k in routes.loc[routes["route"].eq("full_text"), "key"] if not k.startswith("report:")]
    missing = [k for k in keys if k not in pool.index]
    if missing:
        raise RuntimeError(f"{len(missing)} routed records are not in records.csv, e.g. {missing[:3]}; nothing was written")
    return [{"key": k, "pmid": pool.at[k, "pmid"], "doi": pool.at[k, "doi"]} for k in dict.fromkeys(keys)]


def run(get, today, root=ROOT):
    datetime.date.fromisoformat(today)
    path = _path(root)
    existing = pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else None
    records = to_check(root)
    if existing is not None:
        done_today = set(existing.loc[existing["checked_on"] == today, "key"])
        if done_today:  # a later run the same day checks only records that reached full text since (chasing)
            records = [r for r in records if r["key"] not in done_today]
            if not records:
                return None
    block = check_all(records, get, today)[COLUMNS]
    path.parent.mkdir(parents=True, exist_ok=True)
    out = block if existing is None else pd.concat([existing, block], ignore_index=True)
    out.to_csv(path, index=False)
    return block


def excluded_as_retracted(root=ROOT) -> set:
    """Keys any check has found retracted: a later `unreachable` or `not_retracted` never undoes a retraction (final
    review I6)."""
    path = _path(root)
    if not path.exists():
        return set()
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    return set(table.loc[table["verdict"].eq("retracted"), "key"])


if __name__ == "__main__":
    from pws.lit.fetch import http_get
    result = run(http_get, sys.argv[1])
    print("already checked on this date" if result is None else result["verdict"].value_counts().to_string())
