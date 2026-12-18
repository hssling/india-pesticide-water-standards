"""Phase 2, step 18: full-text prompts for the two reader passes, strict collection, adjudication files and the merge
(study 32, plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/18_ft_batches.py write [--set search|chase]
     ... collect [--set search|chase]       read both passes back; stop with exit 4 and redo.txt if any reply is unusable
     ... adjudicated [--set search|chase]   read the adjudicator's replies and merge them into the decisions and rows

`write` takes every record routed `full_text` (data/lit/screening/ta_routes.csv, plus agency reports for the search set:
DEV-5) whose text was obtained (data/lit/fulltext/status.csv, chars > 0), numbers them F0001... (search) or G0001... (chase)
in data_raw/lit/extraction/batches/<set>/ids.csv and writes one prompt file per paper to pass1/ and pass2/: the frozen
docs/prompts/ft_extract.md, the record key and the text. Readers write <id>.reply.md beside each file.

`collect` parses every reply (a missing reply raises), checks rows (`pws.lit.ft.validate_rows`, `include_problems`) and, if
any paper has a problem, lists it in redo.txt and stops without writing results. Otherwise it reconciles each paper on
code-normalised keys and writes data/lit/extraction/ft_decisions.csv (a paper whose text was not obtained is excluded as
full_text_not_retrieved), rows.csv (the agreed rows of agreed papers) and one adjudication prompt per disputed paper in
data_raw/lit/extraction/adjudication/<set>/.

`adjudicated` reads <id>.reply.md there (DECISION, ROWS, NOTES), fills the final decision, replaces the paper's rows with the
adjudicator's (settled_by = adjudicator) and writes data/lit/extraction/adjudication.csv from the NOTES (DEV-7 pattern).
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.extract_schema import EXTRACTION_FIELDS  # noqa: E402
from pws.lit.ft import _block, include_problems, norm_keys, parse_reply, reconcile_paper, row_ids, validate_rows  # noqa: E402

PREFIX = {"search": "F", "chase": "G"}
DECISION_COLUMNS = ["key", "set", "id", "decision1", "reason1", "decision2", "reason2", "status", "final_decision",
                    "final_reason", "settled_by"]
ROW_COLUMNS = ["row_id", "key", "set", *EXTRACTION_FIELDS, "settled_by"]
NOTE_COLUMNS = ["key", "set", "id", "field", "row", "note"]


def _text_path(root, key):
    # The same file name src/17_fulltext.py writes.
    return root / "data_raw" / "lit" / "fulltext" / f"{re.sub(r'[^A-Za-z0-9.-]+', '_', key)}.txt"


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _base(root, set_name):
    return root / "data_raw" / "lit" / "extraction" / "batches" / set_name


def _out(root):
    out = root / "data" / "lit" / "extraction"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _candidates(root, set_name):
    """Keys sent to full text for this set, in a stable order (screened records, then agency reports)."""
    routes = _csv(root / "data" / "lit" / "screening" / "ta_routes.csv")
    keys = routes[(routes["set"] == set_name) & (routes["route"] == "full_text")]["key"].tolist()
    reports = root / "data" / "lit" / "search" / "agency_reports.csv"
    if set_name == "search" and reports.exists():
        rep = _csv(reports)
        keys += [k for k in rep[rep["decision"] == "full_text"]["key"] if k not in keys]
    retractions = root / "data" / "lit" / "retractions.csv"
    if retractions.exists():                       # a retracted paper is removed before full text (final review I6)
        r = _csv(retractions)
        keys = [k for k in keys if k not in set(r.loc[r["verdict"] == "retracted", "key"])]
    return keys


def write(root, set_name):
    prompt = (ROOT / "docs" / "prompts" / "ft_extract.md").read_text(encoding="utf-8").rstrip()
    status = _csv(root / "data" / "lit" / "fulltext" / "status.csv").set_index("key")
    keys = [k for k in _candidates(root, set_name) if k in status.index and int(status.loc[k, "chars"] or 0) > 0]
    base = _base(root, set_name)
    base.mkdir(parents=True, exist_ok=True)
    # Append-only (DEV-8): papers already numbered keep their id and replies; a text that arrives later gets the next id.
    old = _csv(base / "ids.csv") if (base / "ids.csv").exists() else pd.DataFrame(columns=["id", "key"])
    new = [k for k in keys if k not in set(old["key"])]
    start = len(old) + 1
    ids = pd.concat([old, pd.DataFrame({"id": [f"{PREFIX[set_name]}{i:04d}" for i in range(start, start + len(new))],
                                        "key": new})], ignore_index=True)
    ids.to_csv(base / "ids.csv", index=False)
    for pass_name in ("pass1", "pass2"):
        folder = base / pass_name
        folder.mkdir(exist_ok=True)
        for rid, key in zip(ids["id"], ids["key"]):
            if (folder / f"{rid}.md").exists():
                continue
            text = _text_path(root, key).read_text(encoding="utf-8")
            (folder / f"{rid}.md").write_text(f"{prompt}\n\n## Paper\n\nkey: {key}\n\n{text}\n", encoding="utf-8")
    print(f"{set_name}: {len(new)} new paper(s) written to pass1/ and pass2/; {len(ids)} in all")
    return 0


def _read_pass(base, pass_name, ids):
    replies, problems = {}, []
    missing = [rid for rid in ids["id"] if not (base / pass_name / f"{rid}.reply.md").exists()]
    if missing:
        raise ValueError(f"{pass_name}: no reply for {', '.join(missing)}")
    for rid, key in zip(ids["id"], ids["key"]):
        try:
            decision, rows = parse_reply((base / pass_name / f"{rid}.reply.md").read_text(encoding="utf-8"))
        except ValueError as err:
            problems.append(f"{pass_name} {rid} ({key}): {err}")
            continue
        found = validate_rows(rows) + include_problems(decision, rows)
        if decision["key"] != key:
            found.append(f"the reply names key {decision['key']!r}")
        problems += [f"{pass_name} {rid} ({key}): {p}" for p in found]
        replies[rid] = (decision, rows)
    return replies, problems


def _adjudication_prompt(key, text, r1, r2, result):
    def reading(name, decision, rows):
        csv_rows = rows.to_csv(index=False).strip() if not rows.empty else ",".join(EXTRACTION_FIELDS)
        return (f"### {name}\n\nDECISION\nkey,decision,reason\n{key},{decision['decision']},{decision['reason']}\n\n"
                f"ROWS\n{csv_rows}\n")
    prompt = (ROOT / "docs" / "prompts" / "adjudicate.md").read_text(encoding="utf-8").rstrip()
    differ = result["disagreements"]
    note = ("\n### Rows that differ (code-normalised keys)\n\n" + differ.to_csv(index=False)) if len(differ) else ""
    return (f"{prompt}\n\n## Case: full-text disagreement\n\nkey: {key}\n\n{reading('Reader 1', *r1)}\n"
            f"{reading('Reader 2', *r2)}{note}\n## Paper\n\n{text}\n")


def collect(root, set_name):
    if (root / "data" / "lit" / "verification" / "corrections.csv").exists():
        raise ValueError("verification corrections exist: re-collecting would overwrite verified and adjudicated rows "
                         "(final review I3); move data/lit/verification aside deliberately to re-run")
    base = _base(root, set_name)
    ids = _csv(base / "ids.csv")
    p1, prob1 = _read_pass(base, "pass1", ids)
    p2, prob2 = _read_pass(base, "pass2", ids)
    if prob1 or prob2:
        (base / "redo.txt").write_text("\n".join(prob1 + prob2) + "\n", encoding="utf-8")
        print(f"{len(prob1 + prob2)} problem(s): see {base / 'redo.txt'}; nothing written")
        return 4
    (base / "redo.txt").unlink(missing_ok=True)
    adj = root / "data_raw" / "lit" / "extraction" / "adjudication" / set_name
    adj.mkdir(parents=True, exist_ok=True)
    decisions, rows = [], []
    for rid, key in zip(ids["id"], ids["key"]):
        (d1, rows1), (d2, rows2) = p1[rid], p2[rid]
        result = reconcile_paper(d1, rows1, d2, rows2)
        final = {"agreed_include": "include", "agreed_exclude": "exclude"}.get(result["status"], "")
        decisions.append([key, set_name, rid, d1["decision"], d1["reason"], d2["decision"], d2["reason"],
                          result["status"], final, result["reason"], "readers" if final else ""])
        if result["status"] == "agreed_include":
            agreed = result["agreed_rows"].copy()
            agreed["row_id"] = row_ids(agreed)
            agreed["key"], agreed["set"], agreed["settled_by"] = key, set_name, "readers"
            rows.append(agreed[ROW_COLUMNS])
        elif result["status"] == "adjudicate":
            text = _text_path(root, key).read_text(encoding="utf-8")
            (adj / f"{rid}.md").write_text(_adjudication_prompt(key, text, (d1, rows1), (d2, rows2), result),
                                           encoding="utf-8")
    keyed = set(ids["key"])
    status = _csv(root / "data" / "lit" / "fulltext" / "status.csv").set_index("key")
    chars = pd.to_numeric(status["chars"], errors="coerce").fillna(0) if len(status) else pd.Series(dtype=float)
    unwritten = [k for k in _candidates(root, set_name) if k not in keyed and chars.get(k, 0) > 0]
    if unwritten:                     # final review I3: a text was obtained but never sent to the readers
        raise ValueError(f"text obtained but no prompt written for {', '.join(unwritten)}: run `write` first")
    for key in _candidates(root, set_name):
        if key not in keyed:          # text not obtained
            decisions.append([key, set_name, "", "", "", "", "", "not_obtained", "exclude", "full_text_not_retrieved",
                              "code"])
    out = _out(root)
    _merge(out / "ft_decisions.csv", pd.DataFrame(decisions, columns=DECISION_COLUMNS), set_name)
    _merge(out / "rows.csv", pd.concat(rows) if rows else pd.DataFrame(columns=ROW_COLUMNS), set_name)
    n_adj = sum(1 for d in decisions if d[7] == "adjudicate")
    print(f"{set_name}: {len(decisions)} papers, {n_adj} to adjudicate, {sum(len(r) for r in rows)} agreed rows")
    return 0


def _merge(path, frame, set_name):
    """Replace this set's lines in a shared output file, keeping the other set's."""
    if path.exists():
        old = _csv(path)
        frame = pd.concat([old[old["set"] != set_name], frame], ignore_index=True)
    frame.to_csv(path, index=False)


def adjudicated(root, set_name):
    adj = root / "data_raw" / "lit" / "extraction" / "adjudication" / set_name
    out = _out(root)
    decisions = _csv(out / "ft_decisions.csv")
    rows = _csv(out / "rows.csv") if (out / "rows.csv").exists() else pd.DataFrame(columns=ROW_COLUMNS)
    todo = decisions[(decisions["set"] == set_name) & (decisions["status"] == "adjudicate")]
    missing = [rid for rid in todo["id"] if not (adj / f"{rid}.reply.md").exists()]
    if missing:
        raise ValueError(f"no adjudication reply for {', '.join(missing)}")
    notes, new_rows = [], []
    for i, line in todo.iterrows():
        text = (adj / f"{line['id']}.reply.md").read_text(encoding="utf-8")
        decision, got = parse_reply(text)
        problems = validate_rows(got) + include_problems(decision, got)
        if decision["key"] != line["key"]:
            problems.append(f"the reply names key {decision['key']!r}")
        if problems:
            raise ValueError(f"adjudication {line['id']} ({line['key']}): {'; '.join(problems)}")
        decisions.loc[i, "final_decision"] = decision["decision"]
        decisions.loc[i, "final_reason"] = re.split(r"[\s:;,(]+", decision["reason"].strip().lower(), maxsplit=1)[0] \
            if decision["decision"] == "exclude" else ""
        decisions.loc[i, "settled_by"] = "adjudicator"
        if decision["decision"] == "include":
            keyed = norm_keys(got)
            keyed["row_id"] = row_ids(keyed)
            keyed["key"], keyed["set"], keyed["settled_by"] = line["key"], set_name, "adjudicator"
            new_rows.append(keyed[ROW_COLUMNS])
        for n in (_block(text, "NOTES") or [])[1:]:
            if any(c.strip() for c in n):
                cells = [c.strip() for c in n] + ["", "", ""]
                notes.append([line["key"], set_name, line["id"], cells[0], cells[1], ",".join(n[2:]).strip()])
    rows = rows[~rows["key"].isin(todo["key"])]
    rows = pd.concat([rows, *new_rows], ignore_index=True) if new_rows else rows
    decisions.to_csv(out / "ft_decisions.csv", index=False)
    rows[ROW_COLUMNS].to_csv(out / "rows.csv", index=False)
    _merge(out / "adjudication.csv", pd.DataFrame(notes, columns=NOTE_COLUMNS), set_name)
    print(f"{set_name}: {len(todo)} adjudicated, {sum(len(r) for r in new_rows)} rows from the adjudicator")
    return 0


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=["write", "collect", "adjudicated"])
    parser.add_argument("--set", default="search", choices=sorted(PREFIX))
    args = parser.parse_args(argv)
    return {"write": write, "collect": collect, "adjudicated": adjudicated}[args.action](Path(root), args.set)


if __name__ == "__main__":
    sys.exit(main())
