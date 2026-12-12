"""Table 2: registered actives with no named IS 10500 limit and no WHO assessment (study 32)."""
import pandas as pd

from pws.census import food_uses
from pws.consumption import _family, _parts
from pws.tables import registered_view


def family_tonnage(table, synonyms, overrides, aliases, via, year):
    """Per family in one year: lower_t (rows naming a single active) and upper_t (every row naming it, mixtures at full weight);
    a family named twice in one row (an active and its salt) counts once for that row."""
    chem = table[(table["section"] == "chemical") & table["reported"] & (table["year"] == year)]
    acc = {}
    for name, value in chem.groupby("name")["value"].sum().items():
        fams = [_family(p, synonyms, overrides, aliases, via) for p in _parts(name)]
        for f in {f for f in fams if f}:
            lo, up = acc.get(f, (0.0, 0.0))
            acc[f] = (lo + (value if len(fams) == 1 else 0.0), up + value)
    return pd.DataFrame([{"family": f, "lower_t": lo, "upper_t": up} for f, (lo, up) in sorted(acc.items())],
                        columns=["family", "lower_t", "upper_t"])


def gap_list(cov, tonnage, classification, census, synonyms):
    """One row per coverage family, sorted by 2024-25 upper-bound product tonnage (descending)."""
    reg = registered_view(cov)
    gap = reg[(reg["is10500"] != "named_limit") & (reg["who"] == "not_covered")]
    main = set(classification.loc[classification["in_main_set"].astype(str) == "True", "active_key"])
    ton = tonnage.set_index("family")
    rows = []
    for fam, g in gap.groupby("family"):
        members = sorted(g["active_key"])
        census_row = next((r for r in (food_uses(k, census, synonyms) for k in [fam] + members) if r["in_census"]),
                          {"n_crops": 0, "n_pairs": 0, "n_no_limit": 0, "in_census": False})
        in_table = fam in ton.index
        rows.append({"family": fam, "members": "; ".join(members), "status": "; ".join(sorted(set(g["status"]))),
                     "who_state": "not_covered", "is10500": "not_covered",
                     "t_2024_25_lower": float(ton.at[fam, "lower_t"]) if in_table else 0.0,
                     "t_2024_25_upper": float(ton.at[fam, "upper_t"]) if in_table else 0.0,
                     "in_consumption_table": in_table, "hhp_flag": bool(set(members) & main),
                     "in_census": bool(census_row["in_census"]), "n_crops": census_row["n_crops"],
                     "n_food_pairs": census_row["n_pairs"], "n_no_limit": census_row["n_no_limit"]})
    return pd.DataFrame(rows).sort_values(["t_2024_25_upper", "family"], ascending=[False, True]).reset_index(drop=True)
