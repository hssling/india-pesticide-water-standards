"""PRISMA 2020 flow counts for study 32 Phase 2 (plan v0.2), from the files each step writes.

Every count is taken from a file, never typed. Stages, in order: records identified by each database (records carrying
that source after de-duplication, or the search log's retrieved count when given), by agency report and by reference
chasing; after de-duplication; screened at title and abstract; excluded there by code (the first reader's code, both
readers having excluded: DEV-4); reviews kept only for chasing; retracted; sought for full text; not retrieved; assessed;
excluded at full text by each code of `EXCLUSION_REASONS`; non-English records screened; included studies and rows.
"""
import pandas as pd

from pws.lit.eligibility import EXCLUSION_REASONS
from pws.lit.screen import TA_REASONS
from pws.lit.search import is_non_english


def _code(reason) -> str:
    return str(reason or "").strip().lower().split(" ")[0].split(":")[0]


def counts(records: pd.DataFrame, ta_routes: pd.DataFrame, retractions: pd.DataFrame, status: pd.DataFrame,
           ft_decisions: pd.DataFrame, reports: pd.DataFrame, rows: pd.DataFrame | None = None,
           log: pd.DataFrame | None = None) -> pd.DataFrame:
    out = []

    def add(stage, n, note=""):
        out.append({"stage": stage, "n": int(n), "note": note})

    searched = records[records["origin"] == "search"]
    for source in ("pubmed", "europepmc"):
        if log is not None and len(log):
            add(f"identified_{source}", pd.to_numeric(log.loc[log["source"] == source, "retrieved"]).sum(),
                "retrieved, before de-duplication")
        else:
            add(f"identified_{source}", searched["sources"].str.contains(source).sum(),
                "records carrying this source after de-duplication")
    add("identified_reports", (records["origin"] == "report").sum(), "agency reports (register)")
    add("identified_chasing", (records["origin"] == "chase").sum(), "one level of references and citations")
    add("after_dedupe", len(searched), "database records after de-duplication")
    screened = ta_routes
    add("screened", len(screened), "title and abstract, two readers (search and chase sets)")
    excluded = screened[screened["route"] == "exclude"]
    codes = excluded["reason1"].map(_code)
    for code in TA_REASONS:
        add(f"excluded_ta_{code}", (codes == code).sum())
    add("reviews_for_chasing", (screened["route"] == "chase").sum(), "reviews: references chased, not extracted")
    retracted = set()
    if len(retractions):
        latest = retractions.sort_values("checked_on").drop_duplicates("key", keep="last")
        retracted = set(latest.loc[latest["verdict"] == "retracted", "key"])
    add("retracted", len(retracted))
    sought = set(screened.loc[screened["route"] == "full_text", "key"]) - retracted
    sought |= set(reports.loc[reports["decision"] == "full_text", "key"]) if len(reports) else set()
    add("sought_full_text", len(sought), "records routed to full text plus qualifying agency reports")
    chars = pd.to_numeric(status.set_index("key")["chars"], errors="coerce") if len(status) else pd.Series(dtype=float)
    not_paper = set(ft_decisions.loc[ft_decisions["final_reason"].map(_code) == "full_text_not_retrieved", "key"])
    obtained = {k for k in sought if k in chars.index and chars[k] > 0} - not_paper   # a text that is not the paper
    add("not_retrieved", len(sought - obtained))
    add("assessed", len(obtained))
    reasons = ft_decisions.loc[ft_decisions["final_decision"] == "exclude", "final_reason"].map(_code)
    for code in EXCLUSION_REASONS:
        add(f"excluded_ft_{code}", (reasons == code).sum())
    langs = records.loc[records["origin"].isin(["search", "chase"]), "language"] if "language" in records else []
    add("non_english_screened", sum(1 for x in langs if is_non_english(x) is True), "language field lists no English")
    included = set(ft_decisions.loc[ft_decisions["final_decision"] == "include", "key"])
    add("included_studies", len(included))
    n_rows = 0 if rows is None else rows["key"].isin(included).sum()
    add("included_rows", n_rows, "one row per State x pesticide as reported x water type")
    return pd.DataFrame(out, columns=["stage", "n", "note"])
