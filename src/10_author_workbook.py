"""One workbook for the author's batched check (outputs/author_check_workbook.xlsx)."""
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "outputs"


def main():
    key = pd.read_csv(OUT / "author_check_key.csv", keep_default_na=False)
    ans = pd.read_csv(OUT / "author_check_blind_answers.csv", keep_default_na=False)
    sample = key.rename(columns={"state": "our_state", "value": "our_value"}).merge(ans, on=["active_key", "question"]).rename(
        columns={"state": "blind_state", "value": "blind_value"})
    sample["author_mark"] = ""
    top = pd.read_csv(OUT / "table2.csv", keep_default_na=False).head(20)
    top["author_mark"] = ""
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    flag = cov[(cov["who"] == "not_covered") & cov["status"].isin(["banned", "withdrawn", "refused"])][["active_key", "status", "is10500"]]
    options = pd.DataFrame([
        ["Journal of Consumer Protection and Food Safety (Springer)", "rules read for study 25; no charge noted then", "study 25 is already there"],
        ["Indian Journal of Medical Research", "no fee; rules read for study 24", "two of yours are already there"],
        ["Bulletin of the WHO", "no fee; rules read", "three of yours are already there"],
        ["Journal of Water and Health; Water Policy (IWA)", "official pages refuse automated access (403)", "cannot read the rules"],
        ["Journal of Environmental Science and Health B; Springer journals; Current Science; IJCM", "unreadable to automated access", "cannot read the rules"]],
        columns=["journal", "fee and rules", "note"])
    with pd.ExcelWriter(OUT / "author_check_workbook.xlsx") as xl:
        pd.DataFrame({"Sheet": ["sample", "top20_gap", "banned_who_notcovered", "journal_options"],
                      "What to check": ["Our state and an independent re-reading for each sampled cell; mark any cell where the source says otherwise",
                                        "Registered actives with the most tonnage and no named IS 10500 limit or WHO assessment: sources and flags",
                                        "Banned actives WHO's pesticide tables do not cover; WHO's industrial tables may",
                                        "Pick the journal (or paste instructions for one I could not read)"]}).to_excel(xl, sheet_name="README", index=False)
        sample.to_excel(xl, sheet_name="sample", index=False)
        top.to_excel(xl, sheet_name="top20_gap", index=False)
        flag.to_excel(xl, sheet_name="banned_who_notcovered", index=False)
        options.to_excel(xl, sheet_name="journal_options", index=False)
    print(len(sample), len(top), len(flag))


if __name__ == "__main__":
    main()
