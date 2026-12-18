"""Phase 3: write the supplement workbook of the measured layer, outputs/lit/supp_S2.xlsx (ESM 1).

Every sheet is a copy or a stack of a committed Phase 2 output; no number is computed here that a Phase 2 script does
not already write. Third-party text (abstracts, full texts) never enters the workbook.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pws.lit.ft import _code  # noqa: E402
from pws.lit.queries import build_queries  # noqa: E402

DROP_ROW_COLS = ["key", "set", "tested_keys"]


def _csv(root, rel):
    return pd.read_csv(root / rel, dtype=str, keep_default_na=False)


def _first_author(authors):
    return authors.split(";")[0].strip() if authors else ""


def _records(root):
    """records.csv with the hand corrections in record_corrections.csv (authors, title) applied."""
    r = _csv(root, "data/lit/search/records.csv").drop_duplicates("key").set_index("key")
    fix = root / "data/lit/search/record_corrections.csv"
    if fix.exists():
        for _, c in _csv(root, "data/lit/search/record_corrections.csv").iterrows():
            if c.field in r.columns:
                r.loc[c.key, c.field] = c.value
    return r


def _bib(rec, key):
    if key in rec.index:
        x = rec.loc[key]
        first = _first_author(x.get("authors", "")) or ("Central Ground Water Board" if key.startswith("report:cgwb") else "")
        return first, x.get("year", ""), x.get("journal", ""), x.get("title", "")
    return "", "", "", ""


def sheets(root: Path) -> dict:
    root = Path(root)
    rec = _records(root)
    out = {}

    log = _csv(root, "outputs/lit/search_log.csv")
    q = build_queries(root / "data/search/measured_water.yaml")
    log["query"] = log["query_key"].map(lambda k: q.get(k, "") if isinstance(q.get(k, ""), str) else "")
    out["S2.1_search"] = log

    st = _csv(root, "data/lit/extraction/studies.csv")
    bib = st["key"].map(lambda k: _bib(rec, k))
    st.insert(1, "first_author", [b[0] or _first_author(a) for b, a in zip(bib, st["authors"])])
    st.insert(2, "journal", [b[2] for b in bib])
    out["S2.2_included"] = st.drop(columns=["authors"])

    rows = _csv(root, "outputs/lit/flagged_rows.csv")
    out["S2.3_rows"] = rows.drop(columns=[c for c in DROP_ROW_COLS if c in rows.columns])

    out["S2.4_appraisal"] = _csv(root, "outputs/lit/appraisal.csv")

    ft = _csv(root, "data/lit/extraction/ft_decisions.csv")
    ex = ft[ft.final_decision == "exclude"].copy()
    ex["reason"] = ex["final_reason"].map(_code)
    nr = ex[ex.reason == "full_text_not_retrieved"]
    ex = ex[ex.reason != "full_text_not_retrieved"]

    def _bibframe(df):
        b = df["key"].map(lambda k: _bib(rec, k))
        return pd.DataFrame({"key": df["key"].values, "set": df["set"].values,
                             "first_author": [x[0] for x in b], "year": [x[1] for x in b],
                             "journal": [x[2] for x in b], "title": [x[3] for x in b]})

    e = _bibframe(ex)
    e["reason"] = ex["reason"].values
    e["settled_by"] = ex["settled_by"].values
    out["S2.5_ft_excluded"] = e
    out["S2.6_not_retrieved"] = _bibframe(nr)

    out["S2.7_unmatched"] = _csv(root, "outputs/lit/unmatched_analytes.csv")

    t = []
    for i in (1, 2, 3):
        d = _csv(root, f"outputs/lit/table{i}.csv")
        d.insert(0, "table", f"Table {i}")
        t.append(d)
    out["S2.8_tables"] = pd.concat(t, ignore_index=True).fillna("")

    out["S2.9_states"] = _csv(root, "outputs/lit/context_states.csv")

    c = []
    for name, rel in [("agreement between readers", "outputs/lit/agreement.csv"),
                      ("author check, raw", "outputs/lit/author_check_summary.csv"),
                      ("author check, adjudicated error rate", "outputs/lit/author_adjudication_rates.csv")]:
        d = _csv(root, rel)
        d.insert(0, "check", name)
        c.append(d)
    rr = _csv(root, "outputs/lit/reread_dates_counts.csv")
    rr.insert(0, "check", "blind re-read of sampling years and counts")
    c.append(rr)
    out["S2.10_checks"] = pd.concat(c, ignore_index=True).fillna("")

    out["S2.11_corrections"] = _csv(root, "data/lit/verification/corrections.csv")
    conc = []
    for water, name in (("drinking", "table4.csv"), ("source", "table4_source.csv")):
        d = _csv(root, f"outputs/lit/{name}")
        d.insert(0, "water", water)
        conc.append(d)
    out["S2.12_concentrations"] = pd.concat(conc, ignore_index=True).fillna("")
    out["S2.13_above_is10500"] = _csv(root, "outputs/lit/above_rows.csv")
    return out


def main():
    root = Path(__file__).resolve().parents[1]
    s = sheets(root)
    dst = root / "outputs/lit/supp_S2.xlsx"
    with pd.ExcelWriter(dst, engine="openpyxl") as w:
        for name, df in s.items():
            df.to_excel(w, sheet_name=name, index=False)
    print(f"S2 written, {len(s)} sheets")


if __name__ == "__main__":
    main()
