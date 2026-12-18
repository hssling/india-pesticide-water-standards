"""Phase 2, step 15: title-and-abstract batches for the two reader passes, and their strict collection (plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/15_ta_batches.py write [--set search|chase] [--max-chars 60000]
     ... write --set S --pass N --only B07     re-split ONE batch of one pass into two (a safety-filter retry)
     ... collect [--set search|chase]          read both passes back, route every record, measure agreement

`write` reads data_raw/lit/search/records.jsonl, takes the records of the set's origin (agency reports skip this stage:
DEV-5), numbers them T0001... (search) or C0001... (chase), writes the id map to data_raw/lit/screening/<set>/ids.csv and
the same batches to pass1/ and pass2/, each headed by the frozen prompt docs/prompts/ta_screen.md. A title-only record is
batched like any other. Readers write <batch>.csv beside each batch file.

`collect` reads both pass folders with `pws.lit.screen.collect` (which refuses a missing, unknown or repeated id), routes each
record with `pws.lit.review.ta_route` and writes data/lit/screening/ta_routes.csv (all sets), chase_sources.csv (the records
routed `chase`) and a row of outputs/lit/agreement.csv. Adapted from study 27's src/04_ta_batches.py at commit 5e8a479
(without its poisoning adjudication: DEV-4).
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.review import agreement, ta_route  # noqa: E402
from pws.lit.screen import collect, make_batches  # noqa: E402

PREFIX = {"search": "T", "chase": "C"}
ROUTE_COLUMNS = ["key", "set", "id", "pass1", "reason1", "pass2", "reason2", "route"]
AGREE_COLUMNS = ["stage", "set", "n", "percent", "kappa"]


def _records(root, origin):
    path = root / "data_raw" / "lit" / "search" / "records.jsonl"
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    return [{"key": r["key"], "title": r.get("title") or "", "abstract": r.get("abstract") or ""}
            for r in rows if r.get("origin", "search") == origin]


def _batch_text(prompt, batch):
    parts = [prompt.rstrip(), "", "## Records", ""]
    for rid, record in batch:
        parts += [f"id: {rid}", f"title: {record['title']}", f"abstract: {record['abstract'] or '(no abstract)'}", ""]
    return "\n".join(parts)


def write(root, set_name, max_chars):
    prompt = (ROOT / "docs" / "prompts" / "ta_screen.md").read_text(encoding="utf-8")
    base = root / "data_raw" / "lit" / "screening" / set_name
    records = _records(root, set_name)
    batches = make_batches(records, PREFIX[set_name], max_chars)
    base.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([(rid, r["key"]) for b in batches for rid, r in b], columns=["id", "key"]).to_csv(base / "ids.csv",
                                                                                                    index=False)
    for pass_name in ("pass1", "pass2"):
        folder = base / pass_name
        folder.mkdir(exist_ok=True)
        for old in folder.glob("B*.md"):
            old.unlink()
        for n, batch in enumerate(batches, 1):
            (folder / f"B{n:02d}.md").write_text(_batch_text(prompt, batch), encoding="utf-8")
    print(f"{set_name}: {len(records)} records in {len(batches)} batches per pass")


def resplit(root, set_name, pass_no, only):
    """Split one batch file of one pass in two halves (same records, same ids) and drop its answer file if any."""
    prompt = (ROOT / "docs" / "prompts" / "ta_screen.md").read_text(encoding="utf-8")
    folder = root / "data_raw" / "lit" / "screening" / set_name / f"pass{pass_no}"
    path = folder / f"{only}.md"
    ids = pd.read_csv(folder.parent / "ids.csv", dtype=str).set_index("id")["key"].to_dict()
    lookup = {r["key"]: r for r in _records(root, set_name)}
    mine = [line.split(":", 1)[1].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("id: ")]
    half = (len(mine) + 1) // 2
    for suffix, part in (("a", mine[:half]), ("b", mine[half:])):
        if part:
            (folder / f"{only}{suffix}.md").write_text(_batch_text(prompt, [(i, lookup[ids[i]]) for i in part]),
                                                         encoding="utf-8")
    path.unlink()
    path.with_suffix(".csv").unlink(missing_ok=True)


def collect_set(root, set_name):
    base = root / "data_raw" / "lit" / "screening" / set_name
    ids = pd.read_csv(base / "ids.csv", dtype=str)
    expected = ids["id"].tolist()
    one, two = collect(base / "pass1", expected), collect(base / "pass2", expected)
    rows = []
    for rid, key in zip(ids["id"], ids["key"]):
        (d1, r1), (d2, r2) = one[rid], two[rid]
        rows.append({"key": key, "set": set_name, "id": rid, "pass1": d1, "reason1": r1, "pass2": d2, "reason2": r2,
                     "route": ta_route(d1, d2, r1, r2)})
    new = pd.DataFrame(rows, columns=ROUTE_COLUMNS)
    out = root / "data" / "lit" / "screening"
    out.mkdir(parents=True, exist_ok=True)
    routes_path = out / "ta_routes.csv"
    if routes_path.exists():
        old = pd.read_csv(routes_path, dtype=str, keep_default_na=False)
        new = pd.concat([old[old["set"] != set_name], new], ignore_index=True)
    new.to_csv(routes_path, index=False)
    new.loc[new["route"].eq("chase"), ["key", "set", "id"]].to_csv(out / "chase_sources.csv", index=False)
    stats = agreement({r: one[r][0] for r in expected}, {r: two[r][0] for r in expected})
    agree_path = root / "outputs" / "lit" / "agreement.csv"
    agree_path.parent.mkdir(parents=True, exist_ok=True)
    agree = pd.read_csv(agree_path) if agree_path.exists() else pd.DataFrame(columns=AGREE_COLUMNS)
    agree = agree[~((agree["stage"] == "title_abstract") & (agree["set"] == set_name))]
    agree = pd.concat([agree, pd.DataFrame([{"stage": "title_abstract", "set": set_name, **stats}])], ignore_index=True)
    agree[AGREE_COLUMNS].to_csv(agree_path, index=False)
    print(new[new["set"] == set_name]["route"].value_counts().to_string())
    print(f"agreement {stats['percent']:.1f}%, kappa {stats['kappa']:.3f} (n = {stats['n']})")


def main(argv, root=ROOT):
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("write", "collect"))
    parser.add_argument("--set", dest="set_name", choices=tuple(PREFIX), default="search")
    parser.add_argument("--max-chars", type=int, default=60000)
    parser.add_argument("--pass", dest="pass_no", type=int, choices=(1, 2))
    parser.add_argument("--only")
    args = parser.parse_args(argv)
    if args.action == "collect":
        return collect_set(root, args.set_name)
    if args.only:
        if not args.pass_no:
            parser.error("--only needs --pass")
        return resplit(root, args.set_name, args.pass_no, args.only)
    return write(root, args.set_name, args.max_chars)


if __name__ == "__main__":
    main(sys.argv[1:])
