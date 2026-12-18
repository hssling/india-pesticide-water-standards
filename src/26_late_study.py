"""Phase 2, step 26 (DEV-11): add a study that became eligible after verification.

Run: PYTHONPATH=src python src/26_late_study.py KEY PASS1.md PASS2.md --note "why"
The two readers' replies must agree on every compared field (a unit spelt differently is not a difference); anything else
is refused and goes to an adjudicator first. The rows are added to rows.csv (settled_by readers) and the full-text decision
becomes include (settled_by adjudicator).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.check import _unit, formatting_only  # noqa: E402
from pws.lit.ft import COMPARE_FIELDS, canon, norm_keys, parse_reply, row_ids, validate_rows  # noqa: E402


def _same(field, a, b):
    plain = lambda u: _unit(u).replace(".l-1", "/l")  # noqa: E731
    return canon(a) == canon(b) or formatting_only(field, a, b) or (field.endswith("_unit") and plain(a) == plain(b))


def agreed(d1, rows1, d2, rows2):
    if d1["decision"] != "include" or d2["decision"] != "include":
        raise ValueError("both readings must be include")
    k1, k2 = norm_keys(rows1), norm_keys(rows2)
    k1["row_id"], k2["row_id"] = row_ids(k1), row_ids(k2)
    one = set(k1["row_id"]) ^ set(k2["row_id"])
    if one:
        raise ValueError(f"rows in only one reading: {sorted(one)[:3]}")
    other = k2.set_index("row_id")
    bad = [(r["row_id"], f, r[f], other.loc[r["row_id"], f]) for _, r in k1.iterrows() for f in COMPARE_FIELDS
           if not _same(f, r[f], other.loc[r["row_id"], f])]
    if bad:
        raise ValueError(f"{len(bad)} difference(s) for the adjudicator, e.g. {bad[:2]}")
    return k1


def add(rows, decisions, key, new, note):
    if (rows["key"] == key).any():
        raise ValueError(f"{key} is already in the rows")
    new, decisions = new.copy(), decisions.copy()
    hit = decisions["key"] == key
    new["key"], new["set"], new["settled_by"] = key, decisions.loc[hit, "set"].iloc[0], "readers"
    decisions.loc[hit, ["final_decision", "final_reason", "settled_by"]] = ["include", note, "adjudicator"]
    return pd.concat([rows, new[rows.columns]], ignore_index=True), decisions


def main(argv=None, root=ROOT):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("key"), p.add_argument("pass1"), p.add_argument("pass2"), p.add_argument("--note", required=True)
    a = p.parse_args(argv)
    ex = Path(root) / "data/lit/extraction"
    r1, r2 = (parse_reply(Path(f).read_text(encoding="utf-8")) for f in (a.pass1, a.pass2))
    for d, r in (r1, r2):
        if d["key"] != a.key or validate_rows(r):
            raise ValueError(f"{d['key']}: {validate_rows(r)}")
    read = lambda f: pd.read_csv(ex / f, dtype=str, keep_default_na=False)  # noqa: E731
    rows, decisions = add(read("rows.csv"), read("ft_decisions.csv"), a.key, agreed(*r1, *r2), a.note)
    rows.to_csv(ex / "rows.csv", index=False), decisions.to_csv(ex / "ft_decisions.csv", index=False)
    print(f"{a.key}: {int((rows['key'] == a.key).sum())} rows added, {len(rows)} in all")
    return 0


if __name__ == "__main__":
    sys.exit(main())
