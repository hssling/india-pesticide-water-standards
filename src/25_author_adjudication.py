"""Phase 2, step 25 (DEV-11): the author-check differences after a blind adjudication.

`collect` reads the adjudicators' replies in data_raw/lit/author_adjudication/, writes outputs/lit/author_adjudication.csv
(one line per difference: our value, the author's, the settled one, who was right) and author_adjudication_rates.csv (our
error rate per field). `apply` writes the settled values into the extraction rows and logs each in corrections.csv.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.check import _cell, formatting_only  # noqa: E402
from pws.lit.ft import _block  # noqa: E402

SCORED = ("sampling_start", "n_samples", "detected", "detection_frequency", "max_value", "value_unit", "lod_value")
THRESHOLD = 0.05


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _is_na(value):
    return str(value).strip().lower() in ("", "n/a", "na")


def _equal(field, a, b):
    if _is_na(a) or _is_na(b):
        return _is_na(a) and _is_na(b)
    return _cell(a) == _cell(b) or formatting_only(field, a, b) or formatting_only(field, b, a)


def verdict(field, ours, author, settled, note):
    if str(settled).strip().lower() == "unresolved":
        return "unresolved"
    if re.match(r"same\b", str(note).strip().lower()):
        return "same"
    if _equal(field, ours, settled):
        return "ours"
    return "author" if _equal(field, author, settled) else "neither"


def read_values(text, name, asked, row_ids):
    """The VALUES block of one reply as a frame; every point asked must be there once and every row must exist."""
    block = _block(text, "VALUES")
    if not block or [c.strip() for c in block[0]] != ["row_id", "field", "value", "note"]:
        raise ValueError(f"{name}: the VALUES header must be row_id,field,value,note")
    lines = [[c.strip() for c in r[:3]] + [",".join(r[3:]).strip(", ")] for r in block[1:]]
    out = pd.DataFrame(lines, columns=["row_id", "field", "value", "note"]).drop_duplicates(["row_id", "field", "value"])
    unknown = sorted(set(out["row_id"]) - set(row_ids))
    if unknown:
        raise ValueError(f"{name}: unknown row {unknown[:3]}")
    twice = out[out.duplicated(["row_id", "field"])]
    if len(twice):
        raise ValueError(f"{name}: two values for {twice[['row_id', 'field']].values.tolist()[:3]}")
    mine = asked[asked["prompt"] == name]
    owed = set(zip(mine["row_id"], mine["field"])) - set(zip(out["row_id"], out["field"]))
    if owed:
        raise ValueError(f"{name}: no adjudicated value for {sorted(owed)[:3]}")
    return out


def ruled(lines, rulings):
    """The settled values after the controller's rulings (author_check_rulings.csv), one per paper and field."""
    lines = lines.copy()
    study = lines["row_id"].str.split("|").str[0]
    for _, r in rulings.iterrows():
        hit = (study == r["study"]) & (lines["field"] == r["field"])
        lines.loc[hit, "note"] = "ruling: " + r["reason"] + " (adjudicator: " + lines.loc[hit, "value"] + ")"
        lines.loc[hit, "value"] = r["value"]
    return lines


def rates(key, settled, fields=SCORED):
    """Our error rate per field over the sampled cells that apply after adjudication. Unresolved cells are left out."""
    done = settled.set_index(["row_id", "field"])
    table = []
    for field in fields:
        n = bad = 0
        for rid, ours in zip(key["record_id"], key[field]):
            if (rid, field) in done.index:
                v, value = done.loc[(rid, field), "verdict"], done.loc[(rid, field), "adjudicated"]
                if v == "unresolved" or (_is_na(value) and _is_na(ours)):
                    continue
                n, bad = n + 1, bad + (v in ("author", "neither"))
            elif not _is_na(ours) and str(ours).strip().lower() != "unresolved":
                n += 1
        table.append([field, n, bad, bad / n if n else 0.0])
    return pd.DataFrame(table, columns=["field", "n_applicable", "our_errors", "rate"]).set_index("field")


def apply(rows, lines):
    """The settled values written into the rows; `n/a` is stored as an empty cell and `unresolved` changes nothing."""
    rows, log = rows.copy(), []
    at = {r: i for i, r in zip(rows.index, rows["row_id"])}
    for _, x in lines.iterrows():
        if x["value"].lower() == "unresolved":
            continue
        new, before = "" if _is_na(x["value"]) else x["value"], rows.loc[at[x["row_id"]], x["field"]]
        if not _equal(x["field"], before, new):
            rows.loc[at[x["row_id"]], x["field"]] = new
            log.append([x["row_id"], x["field"], before, new, "author_check"])
    return rows, pd.DataFrame(log, columns=["row_id", "field", "before", "after", "by"])


def _all_lines(root):
    d = root / "data_raw/lit/author_adjudication"
    blind = _csv(d / "blind_key.csv")
    asked = blind[blind["prompt"].str.startswith("C")]
    ids = set(_csv(root / "data/lit/extraction/rows.csv")["row_id"])
    parts = [read_values((d / "replies" / f"{n}.md").read_text(encoding="utf-8"), n, asked, ids)
             for n in sorted(asked["prompt"].unique())]
    lines = pd.concat(parts, ignore_index=True)
    return asked, ruled(lines, _csv(root / "data/lit/verification/author_check_rulings.csv")), lines


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=["collect", "apply"])
    args = parser.parse_args(argv)
    root, out = Path(root), Path(root) / "outputs/lit"
    asked, lines, before_rulings = _all_lines(root)
    if args.action == "collect":
        before_rulings.to_csv(root / "data_raw/lit/author_adjudication/settled_before_rulings.csv", index=False)
        m = asked.merge(lines, on=["row_id", "field"], how="left")
        m["ours"] = [b if w == "A" else a for a, b, w in zip(m["A"], m["B"], m["author_is"])]
        m["author"] = [a if w == "A" else b for a, b, w in zip(m["A"], m["B"], m["author_is"])]
        m["verdict"] = [verdict(*x) for x in zip(m["field"], m["ours"], m["author"], m["value"], m["note"])]
        m = m.rename(columns={"value": "adjudicated"})
        m[["row_id", "field", "ours", "author", "adjudicated", "verdict", "note"]].to_csv(
            out / "author_adjudication.csv", index=False)
        table = rates(_csv(out / "author_check_key.csv"), m)
        table.to_csv(out / "author_adjudication_rates.csv")
        print(pd.crosstab(m["field"], m["verdict"]).to_string(), "\n\n", table.to_string())
        print(f"\noverall {table['our_errors'].sum() / table['n_applicable'].sum():.1%}; fields over 5%: "
              f"{', '.join(table.index[table['rate'] > THRESHOLD]) or 'none'}; {len(lines) - len(m)} extra line(s)")
        return 0
    path = root / "data/lit/extraction/rows.csv"
    rows, log = apply(_csv(path), lines)
    rows.to_csv(path, index=False)
    cpath = root / "data/lit/verification/corrections.csv"
    pd.concat([_csv(cpath), log], ignore_index=True).to_csv(cpath, index=False)
    print(f"{len(log)} cell(s) corrected in {log['row_id'].nunique()} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
