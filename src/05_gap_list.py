"""Write outputs/family_tonnage_2024_25.csv and outputs/table2.csv."""
from pathlib import Path

import pandas as pd

from pws.consumption import load_overrides
from pws.dppqs import read_table
from pws.gap import family_tonnage, gap_list

ROOT = Path(__file__).resolve().parents[1]
D, OUT, RAW = ROOT / "data", ROOT / "outputs", ROOT / "data_raw"


def main():
    syn = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    cls = pd.read_csv(D / "study30" / "classification.csv", keep_default_na=False)
    census = pd.read_csv(D / "study24" / "census_pairs.csv")
    ton = family_tonnage(read_table(RAW / "dppqs_pesticidewise_consumption_2021-26.xlsx"), syn, load_overrides(), pd.read_csv(D / "aliases.csv"),
                         pd.read_csv(D / "assess_via.csv"), "2024-25")
    ton.to_csv(OUT / "family_tonnage_2024_25.csv", index=False)
    g = gap_list(cov, ton, cls, census, syn)
    g.to_csv(OUT / "table2.csv", index=False)
    print(len(g), "gap families;", int(g["in_consumption_table"].sum()), "in the consumption table;", int(g["hhp_flag"].sum()), "HHP;",
          round(g["t_2024_25_upper"].sum()), "t upper")
    print(g.head(12)[["family", "t_2024_25_lower", "t_2024_25_upper", "hhp_flag", "n_food_pairs", "n_no_limit"]].round(0).to_string(index=False))


if __name__ == "__main__":
    main()
