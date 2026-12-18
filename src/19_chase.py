"""Phase 2, step 19: one level of reference chasing through OpenAlex (study 32, plan v0.2, DEV-6).

Run: PYTHONPATH=src C:/Python314/python.exe src/19_chase.py

Sources: every included study (ft_decisions.csv final_decision = include), every record routed `chase` at title and abstract
(reviews) and every full-text `review` exclusion, unless the source itself came from chasing (origin = chase): one level
only. For each source, OpenAlex gives its `referenced_works`; each is mapped to a PMID or DOI key (PMID first, as
`pws.lit.search.dedupe` keys records), keys already in data/lit/search/records.csv (by PMID or DOI) are dropped and the new
records are appended to records.csv and data_raw/lit/search/records.jsonl (with the abstract, for screening) with
origin = chase. Agency reports have no identifier and are logged with no references. outputs/lit/chase_log.csv: source,
references, without_identifier, new. No contact address is sent to OpenAlex.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import quote

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

API = "https://api.openalex.org"
FIELDS = "id,ids,doi,title,publication_year,language,abstract_inverted_index,authorships,primary_location,type"
LOG_COLUMNS = ["source", "references", "without_identifier", "new"]


def live_get(url, tries=5):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pws-lit/1.1"}),
                                        timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as err:   # noqa: BLE001 - retried, then raised
            if getattr(err, "code", None) == 404:
                return {"referenced_works": []}
            if attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).exists() else pd.DataFrame()


def sources(root) -> list[str]:
    records = _csv(root / "data/lit/search/records.csv")
    chased = set(records.loc[records["origin"] == "chase", "key"])
    dec = _csv(root / "data/lit/extraction/ft_decisions.csv")
    ta = _csv(root / "data/lit/screening/ta_routes.csv")
    keys = list(dec.loc[dec["final_decision"] == "include", "key"]) if len(dec) else []
    keys += list(ta.loc[ta["route"] == "chase", "key"]) if len(ta) else []
    keys += list(dec.loc[dec["final_reason"] == "review", "key"]) if len(dec) else []
    return [k for k in dict.fromkeys(keys) if k not in chased]


def _abstract(index) -> str:
    if not index:
        return ""
    words = sorted((pos, word) for word, places in index.items() for pos in places)
    return " ".join(w for _, w in words)


def _key(work) -> tuple[str, str, str]:
    pmid = str((work.get("ids") or {}).get("pmid") or "").rstrip("/").rsplit("/", 1)[-1]
    doi = str(work.get("doi") or (work.get("ids") or {}).get("doi") or "").replace("https://doi.org/", "").lower()
    return (f"pmid:{pmid}" if pmid else f"doi:{doi}" if doi else ""), pmid, doi


def _surnames(work) -> str:
    names = [((a.get("author") or {}).get("display_name") or "").split(" ")[-1] for a in work.get("authorships") or []]
    return ";".join(n for n in names if n)


def main(argv=None, root=ROOT, get=live_get):
    root = Path(root)
    records = _csv(root / "data/lit/search/records.csv")
    known_pmid = set(records["pmid"]) - {""}
    known_doi = {d.lower() for d in records["doi"]} - {""}
    log, new_rows = [], []
    for source in sources(root):
        if not source.startswith(("pmid:", "doi:")):
            log.append([source, 0, 0, 0])
            continue
        refs = get(f"{API}/works/{quote(source, safe=':/')}?select=referenced_works").get("referenced_works") or []
        ids = [r.rsplit("/", 1)[-1] for r in refs]
        works = []
        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            works += get(f"{API}/works?filter=openalex:{'|'.join(chunk)}&per-page=50&select={FIELDS}").get("results", [])
        no_id, added = 0, 0
        for work in works:
            key, pmid, doi = _key(work)
            if not key:
                no_id += 1
                continue
            if (pmid and pmid in known_pmid) or (doi and doi in known_doi):
                continue
            known_pmid |= {pmid} - {""}
            known_doi |= {doi} - {""}
            venue = ((work.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            new_rows.append({"key": key, "origin": "chase", "pmid": pmid, "doi": doi, "pmcid": "",
                             "title": work.get("title") or "", "year": str(work.get("publication_year") or ""),
                             "journal": venue, "language": work.get("language") or "", "pub_types": work.get("type") or "",
                             "sources": "openalex", "authors": _surnames(work),
                             "abstract": _abstract(work.get("abstract_inverted_index"))})
            added += 1
        no_id += len(ids) - len(works)            # references OpenAlex could not return are also without identifier
        log.append([source, len(ids), no_id, added])
    if new_rows:
        frame = pd.DataFrame(new_rows)
        pd.concat([records, frame.drop(columns="abstract")], ignore_index=True).fillna("").to_csv(
            root / "data/lit/search/records.csv", index=False)
        with open(root / "data_raw/lit/search/records.jsonl", "a", encoding="utf-8") as fh:
            for r in new_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    (root / "outputs/lit").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log, columns=LOG_COLUMNS).to_csv(root / "outputs/lit/chase_log.csv", index=False)
    print(f"{len(log)} sources chased; {len(new_rows)} new records (origin chase)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
