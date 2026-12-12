"""Supplementary Table S1 (outputs/supp_S1.xlsx): transcribed and computed tables only; no BIS text beyond table rows."""
from pathlib import Path

import pandas as pd

from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "outputs"
NOTE = "WHO's Tables 8.10 and 8.11 (industrial and domestic chemicals) are outside the pesticide tables used; check before treating a banned active as unassessed"


def main():
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    cov["who_other_table_note"] = [NOTE if (r["who"] == "not_covered" and r["status"] in ("banned", "withdrawn", "refused")) else "" for r in cov.to_dict("records")]
    reg = pd.read_csv(D / "source_register.csv", keep_default_na=False)[["source_id", "title", "url", "sha256", "accessed", "status"]]
    chk = pd.concat([pd.read_csv(D / f) for f in ("is10500_table5.csv",)], ignore_index=True)[["row", "pesticide", "limit_ug_l", "page"]].assign(source="IS 10500:2012 Table 5 (PDF page)")
    with pd.ExcelWriter(OUT / "supp_S1.xlsx") as xl:
        cov.to_excel(xl, sheet_name="coverage", index=False)
        for n in ("table1", "table2", "table3"):
            pd.read_csv(OUT / f"{n}.csv", keep_default_na=False).to_excel(xl, sheet_name=n, index=False)
        entries().to_excel(xl, sheet_name="who_entries", index=False)
        reg.to_excel(xl, sheet_name="source_versions", index=False)
        chk.to_excel(xl, sheet_name="transcription_checks", index=False)
        pd.read_csv(OUT / "consumption_share.csv").to_excel(xl, sheet_name="consumption_shares", index=False)
        for n in ("consumption_unmatched_names", "consumption_unregistered_names"):
            pd.read_csv(OUT / f"{n}.csv").to_excel(xl, sheet_name=n[12:30], index=False)
    print("S1 written")


if __name__ == "__main__":
    main()
