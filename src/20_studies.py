"""Phase 2, step 20: the study table, studies sampled before 2000, and duplicate populations (study 32, plan v0.2).

Run: PYTHONPATH=src C:/Python314/python.exe src/20_studies.py              build the table and the candidate pairs
     ... --answers                                                          read the adjudicator's answers and apply them

The first run takes the included studies (data/lit/extraction/ft_decisions.csv final_decision = include) and their rows,
excludes as `before_2000` every study whose sampling ended before 2000 (listed in outputs/lit/before_2000.csv), writes
data/lit/extraction/studies.csv (`pws.lit.studies.study_table`) and the pairs that may report the same samples
(`duplicate_candidates`) to duplicates.csv with one adjudication prompt per pair in
data_raw/lit/extraction/duplicates/<pair_id>.md. The adjudicator answers in <pair_id>.reply.md with a SAME_SAMPLES block.

`--answers` reads every answer (a missing one raises), groups the studies confirmed as the same samples, keeps one per
group (`keep_one`) and excludes the others as `duplicate_population` (settled_by adjudicator). studies.csv then lists only
the studies kept.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.ft import _block  # noqa: E402
from pws.lit.studies import duplicate_candidates, keep_one, study_table  # noqa: E402

DUP_COLUMNS = ["pair_id", "study_a", "study_b", "why", "same_samples", "note"]


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _paths(root):
    ex = root / "data" / "lit" / "extraction"
    return {"rows": ex / "rows.csv", "decisions": ex / "ft_decisions.csv", "studies": ex / "studies.csv",
            "dups": ex / "duplicates.csv", "records": root / "data" / "lit" / "search" / "records.csv",
            "before": root / "outputs" / "lit" / "before_2000.csv",
            "prompts": root / "data_raw" / "lit" / "extraction" / "duplicates"}


def _text(root, key):
    return (root / "data_raw" / "lit" / "fulltext" / f"{re.sub(r'[^A-Za-z0-9.-]+', '_', key)}.txt").read_text(
        encoding="utf-8")


def build(root):
    p = _paths(root)
    decisions = _csv(p["decisions"])
    included = set(decisions.loc[decisions["final_decision"] == "include", "key"])
    rows = _csv(p["rows"])
    rows = rows[rows["key"].isin(included)]
    records = _csv(p["records"]) if p["records"].exists() else pd.DataFrame(columns=["key", "year", "authors"])
    table = study_table(rows, records)
    early = table[pd.to_numeric(table["sampling_end"], errors="coerce") < 2000]
    p["before"].parent.mkdir(parents=True, exist_ok=True)
    early[["study_id", "key", "sampling_start", "sampling_end"]].to_csv(p["before"], index=False)
    hit = decisions["key"].isin(early["key"])
    decisions.loc[hit, ["final_decision", "final_reason", "settled_by"]] = ["exclude", "before_2000", "code"]
    decisions.to_csv(p["decisions"], index=False)
    table = table[~table["key"].isin(early["key"])].reset_index(drop=True)
    table.to_csv(p["studies"], index=False)
    if p["dups"].exists() and (_csv(p["dups"])["same_samples"] != "").any():
        raise RuntimeError(f"{p['dups']} already holds answers; it is not overwritten")
    pairs = duplicate_candidates(table)
    pairs.insert(0, "pair_id", [f"D{i:03d}" for i in range(1, len(pairs) + 1)])
    pairs["same_samples"], pairs["note"] = "", ""
    pairs[DUP_COLUMNS].to_csv(p["dups"], index=False)
    p["prompts"].mkdir(parents=True, exist_ok=True)
    prompt = (ROOT / "docs" / "prompts" / "adjudicate.md").read_text(encoding="utf-8").rstrip()
    by_id = table.set_index("study_id")
    for _, pair in pairs.iterrows():
        parts = [prompt, "", "## Case: duplicate-population question", "",
                 f"study_a: {pair['study_a']}", f"study_b: {pair['study_b']}", f"why they were paired: {pair['why']}", "",
                 by_id.loc[[pair["study_a"], pair["study_b"]]].reset_index().to_csv(index=False, lineterminator="\n")]
        for side in ("study_a", "study_b"):
            parts += [f"## Paper {side} ({pair[side]})", "", _text(root, by_id.loc[pair[side], "key"]), ""]
        (p["prompts"] / f"{pair['pair_id']}.md").write_text("\n".join(parts), encoding="utf-8")
    print(f"{len(table)} studies; {len(early)} sampled before 2000; {len(pairs)} candidate pair(s) to adjudicate")
    return 0


def answers(root):
    p = _paths(root)
    pairs = _csv(p["dups"])
    for i, pair in pairs.iterrows():
        path = p["prompts"] / f"{pair['pair_id']}.reply.md"
        if not path.exists():
            raise ValueError(f"no answer for {pair['pair_id']}")
        block = _block(path.read_text(encoding="utf-8"), "SAME_SAMPLES") or []
        if len(block) < 2 or [c.strip() for c in block[0]][:3] != ["study_a", "study_b", "same_samples"]:
            raise ValueError(f"{pair['pair_id']}: needs a SAME_SAMPLES block with header study_a,study_b,same_samples,note")
        cells = [c.strip() for c in block[1]] + ["", "", "", ""]
        if {cells[0], cells[1]} != {pair["study_a"], pair["study_b"]} or cells[2].lower() not in ("yes", "no"):
            raise ValueError(f"{pair['pair_id']}: the answer must name the pair and say yes or no")
        pairs.loc[i, "same_samples"], pairs.loc[i, "note"] = cells[2].lower(), ",".join(cells[3:]).strip(", ")
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x
    for _, pair in pairs[pairs["same_samples"] == "yes"].iterrows():
        parent[find(pair["study_a"])] = find(pair["study_b"])
    table = _csv(p["studies"])
    groups = {}
    for study in parent:
        groups.setdefault(find(study), []).append(study)
    dropped = set()
    for members in groups.values():
        if len(members) > 1:
            kept = keep_one(table[table["study_id"].isin(members)])
            dropped |= set(members) - {kept}
    decisions = _csv(p["decisions"])
    gone = set(table.loc[table["study_id"].isin(dropped), "key"])
    hit = decisions["key"].isin(gone)
    decisions.loc[hit, ["final_decision", "final_reason", "settled_by"]] = ["exclude", "duplicate_population", "adjudicator"]
    decisions.to_csv(p["decisions"], index=False)
    pairs.to_csv(p["dups"], index=False)
    table[~table["study_id"].isin(dropped)].to_csv(p["studies"], index=False)
    print(f"{(pairs['same_samples'] == 'yes').sum()} pair(s) confirmed; {len(dropped)} study(ies) excluded as duplicates")
    return 0


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--answers", action="store_true")
    args = parser.parse_args(argv)
    return answers(Path(root)) if args.answers else build(Path(root))


if __name__ == "__main__":
    sys.exit(main())
