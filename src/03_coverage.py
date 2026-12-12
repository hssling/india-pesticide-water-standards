"""Run the coverage of every active (443) and write outputs/coverage.csv and outputs/table1.csv."""
from pathlib import Path

import pandas as pd

from pws.coverage import coverage
from pws.indian import annex_d, is10500
from pws.tables import table1
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D, OUT = ROOT / "data", ROOT / "outputs"


def main():
    syn = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
    uni = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
    cov = coverage(uni, syn, is10500(), annex_d(), entries(), pd.read_csv(D / "who_entry_map.csv", keep_default_na=False),
                   pd.read_csv(D / "assess_via.csv"))
    OUT.mkdir(exist_ok=True)
    cov.to_csv(OUT / "coverage.csv", index=False)
    t = table1(cov)
    t.to_csv(OUT / "table1.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
