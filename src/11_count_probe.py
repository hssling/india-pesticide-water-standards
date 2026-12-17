"""Plan v0.2, pre-registration: count the registered searches WITHOUT retrieving any record.

Run: PYTHONPATH=src C:/Python314/python.exe src/11_count_probe.py YYYY-MM-DD
Appends one row per search to outputs/lit/search_counts_preregistration.csv (probe_date, source, query_key, query_sha256,
count). Only counts are sent before registration: PubMed esearch with rettype=count and retmax=0; Europe PMC search with
pageSize=1 via `europepmc_preflight` (a smoke test, then the registered string's hitCount). A string changed after a probe
gets a new hash, so the CSV keeps the history the plan's "What had been seen before registration" section cites.
"""
import csv
import datetime
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.fetch import europepmc_preflight, pubmed_count  # noqa: E402
from pws.lit.queries import build_queries  # noqa: E402
from pws.lit.rules import STOP_RULE_RECORDS  # noqa: E402

OUT = ROOT / "outputs" / "lit" / "search_counts_preregistration.csv"
FIELDS = ("probe_date", "source", "query_key", "query_sha256", "count")


def main(probe_date: str) -> list[dict]:
    datetime.date.fromisoformat(probe_date)
    q = build_queries(ROOT / "data" / "search" / "measured_water.yaml")
    rows = []
    for source, key, counter in (("pubmed", "measured_pubmed", pubmed_count),
                                 ("europepmc", "measured_europepmc",
                                  lambda s: europepmc_preflight(s)["registered_hit_count"])):
        rows.append({"probe_date": probe_date, "source": source, "query_key": key,
                     "query_sha256": hashlib.sha256(q[key].encode("utf-8")).hexdigest()[:16], "count": int(counter(q[key]))})
    new = not OUT.exists()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "a", newline="", encoding="utf-8") as handle:
        w = csv.DictWriter(handle, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    result = main(sys.argv[1])
    total = sum(r["count"] for r in result)
    for r in result:
        print(f"{r['source']:10s} {r['count']:>6d}  ({r['query_sha256']})")
    print(f"combined (before de-duplication): {total}; stop rule {STOP_RULE_RECORDS}: {'OVER' if total > STOP_RULE_RECORDS else 'within'}")
