"""Phase 2, step 13: run the two registered searches and write the record pool (plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/13_search.py YYYY-MM-DD [--author-saw-count N]   (live: PubMed, Europe PMC)

1. Builds the strings from data/search/measured_water.yaml and refuses to run unless their hashes are the registered ones.
2. Counts both (count-only) and applies the stop rule: more than 1,000 records combined and screening does not start until
   the author has seen the count. Then nothing is retrieved, the counts are logged and the script exits with code 3;
   `--author-saw-count N` (N = the combined count the author saw) lets it go on.
3. Retrieves, parses and de-duplicates (`pws.lit.search.dedupe`), and writes
     data/lit/search/records.csv        the pool without abstracts (committed; origin = search)
     data_raw/lit/search/records.jsonl  the same plus abstracts (git-ignored: third-party text)
     outputs/lit/search_log.csv         one row per database: search_date, source, query_key, query_sha256, hit_count,
                                        retrieved, after_dedupe (committed)
Adapted from study 27's src/02_search.py at commit 5e8a479 (two registered searches instead of four; the stop rule added).
Read the committed table back with pd.read_csv(path, dtype=str, keep_default_na=False).
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.queries import build_queries  # noqa: E402
from pws.lit.rules import STOP_RULE_RECORDS, stop_rule  # noqa: E402
from pws.lit.search import dedupe  # noqa: E402

REGISTERED_HASHES = {"measured_pubmed": "241c7000d48eec6f", "measured_europepmc": "900a6b7f04739918"}
SEARCHES = (("pubmed", "measured_pubmed"), ("europepmc", "measured_europepmc"))
TABLE_COLUMNS = ["key", "origin", "pmid", "doi", "pmcid", "title", "year", "journal", "language", "pub_types", "sources", "authors"]
LOG_COLUMNS = ["search_date", "source", "query_key", "query_sha256", "hit_count", "retrieved", "after_dedupe"]


class LiveCalls:
    """The live services (`pws.lit.fetch`)."""

    def pubmed_count(self, query):
        from pws.lit.fetch import pubmed_count
        return pubmed_count(query)

    def europepmc_count(self, query):
        from pws.lit.fetch import europepmc_preflight
        return europepmc_preflight(query)["registered_hit_count"]

    def search_pubmed(self, query):
        from pws.lit.fetch import http_get, http_post, search_pubmed
        return search_pubmed(query, http_get, post=http_post)

    def search_europepmc(self, query):
        from pws.lit.fetch import http_get, http_post, search_europepmc
        return search_europepmc(query, http_get, post=http_post)


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _row(record):
    return {"key": record.key, "origin": "search", "pmid": record.pmid, "doi": record.doi, "pmcid": record.pmcid,
            "title": record.title, "year": record.year, "journal": record.journal, "language": record.language,
            "pub_types": ";".join(record.pub_types), "sources": ";".join(sorted(record.sources)),
            "authors": record.authors}


def _write_log(root, rows):
    path = root / "outputs" / "lit" / "search_log.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=LOG_COLUMNS).to_csv(path, index=False)


def main(argv, calls=None, root=ROOT):
    parser = argparse.ArgumentParser()
    parser.add_argument("search_date")
    parser.add_argument("--author-saw-count", type=int, default=None)
    args = parser.parse_args(argv)
    datetime.date.fromisoformat(args.search_date)
    calls = calls or LiveCalls()

    queries = build_queries(ROOT / "data" / "search" / "measured_water.yaml")
    for key, digest in REGISTERED_HASHES.items():
        if _digest(queries[key]) != digest:
            raise RuntimeError(f"{key} is not the registered string (hash {_digest(queries[key])}, registered {digest})")

    counts = {"pubmed": int(calls.pubmed_count(queries["measured_pubmed"])),
              "europepmc": int(calls.europepmc_count(queries["measured_europepmc"]))}
    log = [{"search_date": args.search_date, "source": src, "query_key": key, "query_sha256": REGISTERED_HASHES[key],
            "hit_count": counts[src], "retrieved": 0, "after_dedupe": ""} for src, key in SEARCHES]
    if stop_rule(counts, args.author_saw_count):
        _write_log(root, log)
        print(f"STOP RULE: {sum(counts.values())} records combined (PubMed {counts['pubmed']}, Europe PMC "
              f"{counts['europepmc']}) exceed {STOP_RULE_RECORDS}. Nothing was retrieved. Show the author this count; "
              f"run again with --author-saw-count {sum(counts.values())} once they have seen it.")
        return 3

    found = {"pubmed": calls.search_pubmed(queries["measured_pubmed"]),
             "europepmc": calls.search_europepmc(queries["measured_europepmc"])}
    pool = dedupe(found["pubmed"] + found["europepmc"])
    for row in log:
        row["retrieved"] = len(found[row["source"]])
        row["after_dedupe"] = len(pool)

    table = root / "data" / "lit" / "search" / "records.csv"
    raw = root / "data_raw" / "lit" / "search" / "records.jsonl"
    table.parent.mkdir(parents=True, exist_ok=True)
    raw.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([_row(r) for r in pool], columns=TABLE_COLUMNS).to_csv(table, index=False)
    with open(raw, "w", encoding="utf-8") as fh:
        for r in pool:
            fh.write(json.dumps({**_row(r), "abstract": r.abstract}, ensure_ascii=False) + "\n")
    _write_log(root, log)
    print(f"PubMed {counts['pubmed']} hits / {len(found['pubmed'])} retrieved; Europe PMC {counts['europepmc']} / "
          f"{len(found['europepmc'])}; {len(pool)} after de-duplication")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
