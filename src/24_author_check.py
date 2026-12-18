"""Phase 2, step 24: the author check: a seeded draw, a blind workbook for the author and the scoring of the answers
(study 32, plan v0.2; study 27 rule).

Run: PYTHONPATH=src C:/Python314/python.exe src/24_author_check.py draw
     ... score ANSWERS.xlsx

`draw` takes 60 verified extraction rows stratified by water type (`check.draw_sample`, seed 32) and 20 papers excluded at
full text (`check.draw_excluded`, seed 32; papers never obtained are left out: there is nothing to re-read). It writes
  outputs/lit/author_check_draw.xlsx    the draw as a deposited fact (`check.write_sample`; it carries values: not for the
                                        author)
  outputs/lit/author_check_key.csv      the key (`check.author_key`) and, for the exclusions, author_check_key_excl.csv
  outputs/lit/author_check_workbook.xlsx the BLIND workbook for the author: sheet `rows` (record_id, paper link, State,
                                        water type and analyte as printed, then a blank cell per checked field), sheet
                                        `exclusions` (record_id, link, blank decision and reason), sheet `unresolved`
                                        (points the adjudicator could not settle) and sheet `instructions`.
State, water type and analyte identify the row, so the author is shown them; the rows are scored on the other seven fields
(SCORED_FIELDS).

`score` reads the author's filled workbook, computes the overall cell error rate (`check.error_rate`), the fields to redo
(`check.fields_to_redo`, threshold 0.05, at least 20 applicable rows) and the exclusion error rate (a different decision,
or a different reason code when both exclude), writes outputs/lit/author_check_summary.csv and author_check_disagreements.csv
and prints REDO with the steps to redo when any rate is strictly above 5%.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.check import (AUTHOR_CHECK_FIELDS, OPTIONAL_FIELDS, author_key, draw_excluded, draw_sample,  # noqa: E402
                           error_rate, error_rate_by_field, fields_to_redo, needs_redo, write_sample)

IDENTIFIERS = ("state", "water_type", "analyte_reported")
SCORED_FIELDS = tuple(f for f in AUTHOR_CHECK_FIELDS if f not in IDENTIFIERS)
THRESHOLD, MIN_APPLICABLE, SEED = 0.05, 20, 32
INSTRUCTIONS = [
    "Open each paper from its link. Do not look at our extraction.",
    "Sheet rows: for the State, water type and analyte shown, write what the paper reports in each blank column.",
    "Copy numbers as printed (do not convert units). Write n/a where the paper gives no sample count, maximum, unit, detection frequency or LOD.",
    "detected: yes or no. value_unit: as printed (e.g. ug/L, ng/L). sampling_start: the first year sampled.",
    "Sheet exclusions: decision include or exclude; if exclude, reason = one code from the list in docs/prompts/ft_extract.md.",
    "Sheet unresolved: points the adjudicator could not settle; write your reading in the column answer.",
]


def _csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False) if Path(path).exists() else pd.DataFrame()


def link(key: str, reports: pd.DataFrame | None = None) -> str:
    kind, _, ident = str(key).partition(":")
    if kind == "pmid":
        return f"https://pubmed.ncbi.nlm.nih.gov/{ident}/"
    if kind == "doi":
        return f"https://doi.org/{ident}"
    if kind == "pmcid":
        return f"https://www.ncbi.nlm.nih.gov/pmc/articles/{ident}/"
    if reports is not None and len(reports) and key in set(reports["key"]):
        return reports.set_index("key").loc[key, "url"]
    return key


def _paths(root):
    lit = root / "outputs" / "lit"
    return {"lit": lit, "draw": lit / "author_check_draw.xlsx", "key": lit / "author_check_key.csv",
            "key_excl": lit / "author_check_key_excl.csv", "book": lit / "author_check_workbook.xlsx",
            "summary": lit / "author_check_summary.csv", "bad": lit / "author_check_disagreements.csv"}


def draw(root):
    p = _paths(root)
    p["lit"].mkdir(parents=True, exist_ok=True)
    decisions = _csv(root / "data/lit/extraction/ft_decisions.csv")
    included = set(decisions.loc[decisions["final_decision"] == "include", "key"])
    rows = _csv(root / "data/lit/extraction/rows.csv")
    rows = rows[rows["key"].isin(included)]
    sample = draw_sample(rows.rename(columns={"row_id": "record_id"}), n=60, seed=SEED, strata="water_type")
    excl = decisions[(decisions["final_decision"] == "exclude") & (decisions["final_reason"] != "full_text_not_retrieved")]
    excl = draw_excluded(excl.rename(columns={"key": "record_id"})[["record_id", "final_decision", "final_reason"]],
                         n=20, seed=SEED)
    write_sample(sample, excl, p["draw"], seed=SEED)
    author_key(sample.rename(columns={"record_id": "row_id"})).to_csv(p["key"], index=False)
    excl.rename(columns={"final_decision": "decision", "final_reason": "reason"}).to_csv(p["key_excl"], index=False)
    reports = _csv(root / "data/lit/search/agency_reports.csv")
    blind = pd.DataFrame({"record_id": sample["record_id"], "paper": [link(k, reports) for k in sample["key"]],
                          **{f: sample[f] for f in IDENTIFIERS}})
    for f in SCORED_FIELDS:
        blind[f] = ""
    ex = pd.DataFrame({"record_id": excl["record_id"], "paper": [link(k, reports) for k in excl["record_id"]],
                       "decision": "", "reason": ""})
    unresolved = pd.concat([_csv(root / "data/lit/verification/unresolved.csv"), extraction_unresolved(root)],
                           ignore_index=True)
    if len(unresolved):                        # a sampled row is answered blind in `rows`: its notes would reveal values
        unresolved = unresolved[~unresolved["row_id"].isin(set(sample["record_id"]))]
    if len(unresolved):                        # one question per cell, with every adjudicator's note on it
        unresolved["note"] = unresolved["note"].fillna("").astype(str)
        unresolved = (unresolved.groupby(["row_id", "field"], sort=False, as_index=False)
                      .agg({**{c: "first" for c in unresolved.columns if c not in ("row_id", "field", "note")},
                            "note": lambda n: " | ".join(dict.fromkeys(x for x in n if x.strip()))}))
        unresolved = unresolved[[c for c in ("id", "key", "row_id", "field", "note") if c in unresolved.columns]]
    if len(unresolved):
        unresolved = unresolved.assign(paper=[link(k, reports) for k in unresolved["key"]], answer="")
    with pd.ExcelWriter(p["book"]) as writer:
        pd.DataFrame({"instructions": INSTRUCTIONS}).to_excel(writer, sheet_name="instructions", index=False)
        blind.to_excel(writer, sheet_name="rows", index=False)
        ex.to_excel(writer, sheet_name="exclusions", index=False)
        (unresolved if len(unresolved) else pd.DataFrame(columns=["key", "row_id", "field", "note", "answer"])).to_excel(
            writer, sheet_name="unresolved", index=False)
    print(f"{len(sample)} rows and {len(ex)} exclusions drawn (seed {SEED}); blind workbook: {p['book']}")
    return 0


def _code(reason) -> str:
    return str(reason or "").strip().lower().split(" ")[0].split(":")[0]


def score_exclusions(key: pd.DataFrame, answers: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    """Share of sampled exclusions the author decides differently (or, both excluding, with a different reason code)."""
    merged = key.merge(answers, on="record_id", how="left", suffixes=("_key", "_author"))
    if merged["decision_author"].isna().any() or (merged["decision_author"].astype(str).str.strip() == "").any():
        raise ValueError("every sampled exclusion needs the author's decision")
    dec_k = merged["decision_key"].str.strip().str.lower()
    dec_a = merged["decision_author"].astype(str).str.strip().str.lower()
    wrong = (dec_k != dec_a) | ((dec_k == "exclude") & (merged["reason_key"].map(_code) != merged["reason_author"].map(_code)))
    bad = merged[wrong]
    return len(bad) / len(merged), bad


def verdict(rates: dict, field_redo: list) -> list:
    """The steps to redo: extraction fields, or the full-text decisions, whose error rate is strictly above 5%."""
    steps = []
    if field_redo or needs_redo(rates["rows_overall"], THRESHOLD):
        steps.append("extraction and verification of: " + (", ".join(field_redo) or "all fields with a disagreement"))
    if needs_redo(rates["exclusions"], THRESHOLD):
        steps.append("full-text eligibility decisions")
    return steps


def score(root, answers_path):
    p = _paths(root)
    key = _csv(p["key"])[["record_id", *SCORED_FIELDS]]
    book = pd.read_excel(answers_path, sheet_name=None, dtype=str, keep_default_na=False)   # "n/a" is an answer
    answers = book["rows"].fillna("")[["record_id", *SCORED_FIELDS]]
    optional = tuple(f for f in OPTIONAL_FIELDS if f in SCORED_FIELDS)
    overall, bad = error_rate(key, answers, SCORED_FIELDS, optional)
    by_field = error_rate_by_field(key, answers, SCORED_FIELDS, optional)
    redo = fields_to_redo(key, answers, THRESHOLD, SCORED_FIELDS, optional, MIN_APPLICABLE)
    ex_rate, ex_bad = score_exclusions(_csv(p["key_excl"]), book["exclusions"].fillna(""))
    summary = by_field.reset_index()
    summary = pd.concat([summary, pd.DataFrame([{"field": "ALL_ROW_FIELDS", "rate": overall},
                                                {"field": "EXCLUSIONS", "rate": ex_rate, "n_checked": len(_csv(p["key_excl"]))}])],
                        ignore_index=True)
    summary.to_csv(p["summary"], index=False)
    pd.concat([bad.assign(check_set="extraction_row"),
               ex_bad.rename(columns={"decision_key": "key", "decision_author": "answer"})[["record_id", "key", "answer"]]
               .assign(field="decision", check_set="full_text_exclusion")], ignore_index=True).to_csv(p["bad"], index=False)
    steps = verdict({"rows_overall": overall, "exclusions": ex_rate}, redo)
    print(f"rows: {overall:.1%} of cells differ; exclusions: {ex_rate:.1%}")
    print("REDO: " + "; ".join(steps) if steps else "No redo: every rate is at or below 5%.")
    return 5 if steps else 0


def extraction_unresolved(root):
    """Cells the full-text adjudicator left `unresolved` in rows.csv, each with the adjudicator's notes on that field."""
    rows = _csv(root / "data/lit/extraction/rows.csv")
    adj_path = root / "data/lit/extraction/adjudication.csv"
    notes = _csv(adj_path) if adj_path.exists() else pd.DataFrame(columns=["key", "field", "note"])
    out = []
    for _, r in rows.iterrows():
        for field in rows.columns:
            if str(r[field]).strip().lower() == "unresolved":
                said = notes[(notes["key"] == r["key"]) & (notes["field"] == field)]["note"]
                out.append({"key": r["key"], "row_id": r["row_id"], "field": field, "note": " | ".join(said)})
    return pd.DataFrame(out, columns=["key", "row_id", "field", "note"])


def main(argv=None, root=ROOT):
    argv = list(sys.argv[1:] if argv is None else argv)
    root = Path(root)
    if argv[:1] == ["draw"]:
        return draw(root)
    if argv[:1] == ["score"] and len(argv) == 2:
        return score(root, argv[1])
    raise SystemExit("usage: 24_author_check.py draw | score ANSWERS.xlsx")


if __name__ == "__main__":
    sys.exit(main())
