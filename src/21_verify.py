"""Phase 2, step 21: the verification pass over every extracted row, its comparison by code and the adjudicated corrections
(study 32, plan v0.2; adapted from study 27's src/10_verify.py at commit 5e8a479).

Run: PYTHONPATH=src C:/Python314/python.exe src/21_verify.py write
     ... collect                 compare the verifier's values with rows.csv; disagreements go to the adjudicator (DEV-7)
     ... collect --adjudicated   apply the adjudicator's values to rows.csv and log every change

`write` sends every row of every included study (ft_decisions.csv final_decision = include) to a verifier who did not
extract it: one prompt per study in data_raw/lit/verification/batches/ (V0001.md...; ids.csv maps them), made of the
frozen docs/prompts/verify.md, the number of pesticides the paper says it tested and the analytes that have rows (flagged
when `summarise.panel_incomplete` finds fewer rows than analytes), the rows, then the text. data/lit/verification/sent.csv
is the primary reading as sent.

`collect` reads V0001.reply.csv... (row_id,field,value) strictly: every row sent needs every field; `NR` counts as blank.
`pws.lit.check.verify_compare` compares numbers as numbers; points that differ only in spelling (`formatting_only`) or a unit
left blank on a row with no value are dropped before adjudication. A verifier line for a row that was not sent (`missing`, or an
unknown row_id) is never added: it goes to the adjudicator as a missing row. data/lit/verification/to_adjudicate.csv lists
every item; one adjudication prompt per study is written to data_raw/lit/verification/adjudication/.

`collect --adjudicated` reads each <id>.reply.md (a VALUES block row_id,field,value,note; a ROWS block for a missing row
the adjudicator confirms), applies the values to data/lit/extraction/rows.csv and appends every change to
data/lit/verification/corrections.csv (row_id, field, before, after, by). `unresolved` values go to unresolved.csv for the
author and change nothing.
"""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.check import formatting_only, verify_compare  # noqa: E402
from pws.lit.extract_schema import EXTRACTION_FIELDS  # noqa: E402
from pws.lit.ft import _block, norm_keys, row_ids, validate_rows  # noqa: E402
from pws.lit.rules import verify_fields  # noqa: E402
from pws.lit.summarise import panel_incomplete  # noqa: E402

FIELDS = list(verify_fields())
TODO_COLUMNS = ["id", "key", "row_id", "field", "primary", "verifier"]
CORRECTION_COLUMNS = ["row_id", "field", "before", "after", "by"]
UNRESOLVED_COLUMNS = ["id", "key", "row_id", "field", "note"]


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _paths(root):
    v = root / "data" / "lit" / "verification"
    raw = root / "data_raw" / "lit" / "verification"
    return {"rows": root / "data" / "lit" / "extraction" / "rows.csv", "dir": v, "sent": v / "sent.csv",
            "todo": v / "to_adjudicate.csv", "corrections": v / "corrections.csv", "unresolved": v / "unresolved.csv",
            "batches": raw / "batches", "adjudication": raw / "adjudication",
            "decisions": root / "data" / "lit" / "extraction" / "ft_decisions.csv"}


def _text(root, key):
    return (root / "data_raw" / "lit" / "fulltext" / f"{re.sub(r'[^A-Za-z0-9.-]+', '_', key)}.txt").read_text(
        encoding="utf-8")


def _included(root, p):
    decisions = _csv(p["decisions"])
    keys = set(decisions.loc[decisions["final_decision"] == "include", "key"])
    rows = _csv(p["rows"])
    return rows[rows["key"].isin(keys)]


def write(root):
    p = _paths(root)
    rows = _included(root, p)
    short = set(panel_incomplete(rows)["study_id"]) if len(rows) else set()
    keys = sorted(rows["key"].unique())
    ids = pd.DataFrame({"id": [f"V{i:04d}" for i in range(1, len(keys) + 1)], "key": keys})
    p["batches"].mkdir(parents=True, exist_ok=True)
    p["dir"].mkdir(parents=True, exist_ok=True)
    ids.to_csv(p["batches"] / "ids.csv", index=False)
    prompt = (ROOT / "docs" / "prompts" / "verify.md").read_text(encoding="utf-8").rstrip()
    for rid, key in zip(ids["id"], ids["key"]):
        mine = rows[rows["key"] == key]
        tested = pd.to_numeric(mine["analytes_tested"], errors="coerce").max()
        panel = (f"The paper says it tested {'an unstated number of' if pd.isna(tested) else int(tested)} pesticide(s). "
                 f"Analytes with rows: {', '.join(sorted(mine['analyte_reported'].unique()))}.")
        if set(mine["study_id"]) & short:
            panel += " There are fewer rows than pesticides tested: look for the missing analytes."
        table = mine[["row_id", *FIELDS]].to_csv(index=False, lineterminator="\n")
        (p["batches"] / f"{rid}.md").write_text(f"{prompt}\n\n## This paper\n\nkey: {key}\n\n{panel}\n\n## Rows\n\n{table}\n"
                                                f"## Paper\n\n{_text(root, key)}\n", encoding="utf-8")
    rows[["row_id", "key", *FIELDS]].to_csv(p["sent"], index=False)
    print(f"{len(ids)} studies, {len(rows)} rows sent for verification")
    return 0


def _reply(path):
    reader = csv.reader(io.StringIO(path.read_text(encoding="utf-8-sig")))
    header = [h.strip() for h in next(reader, [])]
    if header != ["row_id", "field", "value"]:
        raise ValueError(f"{path.name}: the header must be row_id,field,value")
    lines = [[c.strip() for c in r] for r in reader if any(c.strip() for c in r)]
    bad = [r for r in lines if len(r) != 3]
    if bad:
        raise ValueError(f"{path.name}: {len(bad)} line(s) without exactly 3 cells, e.g. {bad[0]}")
    return lines


_UNIT_OF = {"value_unit": ("max_value", "central_value"), "lod_unit": ("lod_value",)}


def _no_consequence(d, primary):
    """A point the adjudicator need not see: the readings differ only in spelling (`formatting_only`), or the primary
    left a unit blank on a row with no value for it to qualify (a non-detect)."""
    if formatting_only(d["field"], d["primary"], d["verifier"]):
        return True
    if d["field"] in _UNIT_OF and not str(d["primary"]).strip():
        own = primary.loc[primary["record_id"] == d["record_id"]].iloc[0]
        return all(not str(own[f]).strip() or str(own[f]).lower() == "nan" for f in _UNIT_OF[d["field"]])
    return False


def collect(root):
    p = _paths(root)
    ids = _csv(p["batches"] / "ids.csv")
    sent = _csv(p["sent"])
    missing = [rid for rid in ids["id"] if not (p["batches"] / f"{rid}.reply.csv").exists()]
    if missing:
        raise ValueError(f"no verifier reply for {', '.join(missing)}")
    values, todo, problems = {}, [], []
    for rid, key in zip(ids["id"], ids["key"]):
        mine = set(sent.loc[sent["key"] == key, "row_id"])
        for row_id, field, value in _reply(p["batches"] / f"{rid}.reply.csv"):
            if row_id not in mine:
                todo.append([rid, key, row_id, field, "", value])     # a row the extraction lacks: never added here
            elif field not in FIELDS:
                problems.append(f"{rid}: unknown field {field!r}")
            else:
                values.setdefault(row_id, {})[field] = "" if value.upper() == "NR" else value
        for row_id in sorted(mine):
            absent = [f for f in FIELDS if f not in values.get(row_id, {})]
            if absent:
                problems.append(f"{rid}: row {row_id} lacks {', '.join(absent)}")
    if problems:
        raise ValueError("; ".join(problems[:10]))
    verifier = pd.DataFrame([{"record_id": r, **v} for r, v in values.items()], columns=["record_id", *FIELDS])
    primary = sent.rename(columns={"row_id": "record_id"})[["record_id", *FIELDS]]
    differ = verify_compare(primary, verifier, fields=FIELDS)
    differ = differ[[not _no_consequence(d, primary) for _, d in differ.iterrows()]]
    owner = sent.set_index("row_id")["key"]
    id_of = ids.set_index("key")["id"]
    for _, d in differ.iterrows():
        key = owner[d["record_id"]]
        todo.append([id_of[key], key, d["record_id"], d["field"], d["primary"], d["verifier"]])
    todo = pd.DataFrame(todo, columns=TODO_COLUMNS)
    todo.to_csv(p["todo"], index=False)
    p["adjudication"].mkdir(parents=True, exist_ok=True)
    prompt = (ROOT / "docs" / "prompts" / "adjudicate.md").read_text(encoding="utf-8").rstrip()
    rows = _csv(p["rows"])
    for (rid, key), items in todo.groupby(["id", "key"]):
        own = rows[rows["key"] == key][["row_id", *EXTRACTION_FIELDS]].to_csv(index=False, lineterminator="\n")
        asked = items[["row_id", "field", "primary", "verifier"]].to_csv(index=False, lineterminator="\n")
        (p["adjudication"] / f"{rid}.md").write_text(
            f"{prompt}\n\n## Case: verification disagreement\n\nkey: {key}\n\n### Points to settle (primary = the "
            f"extraction; verifier = the re-reading; a row_id not in the rows below is a row the verifier says is "
            f"missing)\n\n{asked}\n### The study's rows\n\n{own}\n## Paper\n\n{_text(root, key)}\n", encoding="utf-8")
    print(f"{len(sent)} rows compared: {len(todo)} point(s) for the adjudicator in {todo['id'].nunique()} studies")
    return 0


def adjudicated(root):
    p = _paths(root)
    todo = _csv(p["todo"])
    rows = _csv(p["rows"])
    corrections, unresolved = [], []
    for (rid, key), items in todo.groupby(["id", "key"]):
        path = p["adjudication"] / f"{rid}.reply.md"
        if not path.exists():
            raise ValueError(f"no adjudication reply for {rid}")
        text = path.read_text(encoding="utf-8")
        answered = set()
        block = _block(text, "VALUES") or []
        if block and [c.strip() for c in block[0]][:3] != ["row_id", "field", "value"]:
            raise ValueError(f"{rid}: the VALUES header must be row_id,field,value,note")
        for cells in block[1:]:
            cells = [c.strip() for c in cells] + ["", "", "", ""]
            row_id, field, value, note = cells[0], cells[1], cells[2], ",".join(cells[3:]).strip(", ")
            answered.add((row_id, field))
            if value.lower() == "unresolved":
                unresolved.append([rid, key, row_id, field, note])
                continue
            hit = rows.index[rows["row_id"] == row_id]
            if len(hit) != 1 or field not in FIELDS:
                continue                      # a missing row is answered in ROWS, not VALUES
            before = rows.loc[hit[0], field]
            if str(before) != value:
                rows.loc[hit[0], field] = value
                corrections.append([row_id, field, before, value, "adjudicator"])
        new = _block(text, "ROWS")
        if new and len(new) > 1:
            frame = pd.DataFrame([[c.strip() for c in r] for r in new[1:] if any(c.strip() for c in r)],
                                 columns=[c.strip() for c in new[0]])
            if list(frame.columns) != list(EXTRACTION_FIELDS):
                raise ValueError(f"{rid}: the ROWS block must have the extraction columns")
            problems = validate_rows(frame)
            if problems:
                raise ValueError(f"{rid}: {'; '.join(problems)}")
            keyed = norm_keys(frame)
            keyed["row_id"] = row_ids(keyed)
            keyed = keyed[~keyed["row_id"].isin(rows["row_id"])]
            keyed["key"], keyed["set"] = key, rows.loc[rows["key"] == key, "set"].iloc[0]
            keyed["settled_by"] = "adjudicator"
            rows = pd.concat([rows, keyed[rows.columns]], ignore_index=True)
            corrections += [[r, "row", "", "added", "adjudicator"] for r in keyed["row_id"]]
        owed = {(r, f) for r, f in zip(items["row_id"], items["field"]) if r in set(rows["row_id"])} - answered
        if owed:
            raise ValueError(f"{rid}: no adjudicated value for {sorted(owed)[:5]}")
    rows.to_csv(p["rows"], index=False)
    old = _csv(p["corrections"]) if p["corrections"].exists() else pd.DataFrame(columns=CORRECTION_COLUMNS)
    pd.concat([old, pd.DataFrame(corrections, columns=CORRECTION_COLUMNS)], ignore_index=True).to_csv(
        p["corrections"], index=False)
    pd.DataFrame(unresolved, columns=UNRESOLVED_COLUMNS).to_csv(p["unresolved"], index=False)
    print(f"{len(corrections)} correction(s) applied; {len(unresolved)} unresolved point(s) for the author")
    return 0


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=["write", "collect"])
    parser.add_argument("--adjudicated", action="store_true")
    args = parser.parse_args(argv)
    root = Path(root)
    if args.action == "write":
        return write(root)
    return adjudicated(root) if args.adjudicated else collect(root)


if __name__ == "__main__":
    sys.exit(main())
