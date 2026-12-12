"""Table 3: the 18 IS 10500 rows with Indian status, the three limits, WHO values and ratios (outputs/table3.csv)."""
from pathlib import Path

import pandas as pd

from pws.compare import limits
from pws.indian import annex_d, is10500
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "outputs"


def main():
    syn = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
    uni = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False).set_index("active_key")
    t5 = is10500()
    lim = limits(t5, annex_d(), entries(), syn)
    lim["active_keys"] = [";".join(k) for k in t5["active_keys"]]
    lim["indian_status"] = ["; ".join(sorted({uni.at[k, "status"] for k in ks})) for ks in t5["active_keys"]]
    lim["note"] = [n or "" for n in lim["note"]]
    lim.loc[lim["who_gv_ug_l"].notna() | lim["who_hbv_ug_l"].notna(), "note"] = [
        (n + "; " if n else "") + "IS 10500 listed WHO's third edition (2008) among its references; WHO values are from the current edition" for n in lim.loc[
            lim["who_gv_ug_l"].notna() | lim["who_hbv_ug_l"].notna(), "note"]]
    lim = lim.fillna("")
    lim.to_csv(OUT / "table3.csv", index=False)
    print(lim[["pesticide", "indian_status", "is10500_ug_l", "is14543_ug_l", "who_gv_ug_l", "who_hbv_ug_l"]].to_string(index=False))


if __name__ == "__main__":
    main()
