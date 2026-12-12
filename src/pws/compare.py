"""Comparison of the limits for the pesticides named in IS 10500 Table 5 (study 32, Table 3).

One row per Table 5 row. IS 14543 and FSSAI apply 0.1 ug/L to each Annex D pesticide. WHO columns use the strongest numeric WHO state for the
named parent: a guideline value, else a health-based value (kind recorded). A WHO group row (atrazine with its metabolites) is noted.
"""
from pathlib import Path

import pandas as pd

from pws.universe import parent_key

PACKAGED_UG_L = 0.1


def limits(is10500, annexd, who_entries, synonyms):
    ad = {parent_key(k, synonyms) for ks in annexd["active_keys"] for k in ks}
    emap = pd.read_csv(Path(__file__).resolve().parents[2] / "data" / "who_entry_map.csv", keep_default_na=False)
    fam_entries = {}
    for r in who_entries.to_dict("records"):
        for k in str(emap.loc[emap["entry"] == r["entry"], "active_keys"].iloc[0]).split(";"):
            if k:
                fam_entries.setdefault(parent_key(k, synonyms), []).append(r)
    out = []
    for r in is10500.to_dict("records"):
        fam = parent_key(r["active_keys"][0], synonyms)
        e = fam_entries.get(fam, [])
        gv = [x for x in e if x["state"] == "guideline_value"]
        hb = [x for x in e if x["state"] == "health_based_value_only"]
        pick = (gv or hb or [None])[0]
        lim = float(r["limit_ug_l"])
        in_packaged = fam in ad
        out.append({"pesticide": r["pesticide"], "family": fam, "is10500_ug_l": lim,
                    "is14543_ug_l": PACKAGED_UG_L if in_packaged else float("nan"),
                    "who_value_ug_l": float(pick["value_ug_l"]) if pick else float("nan"),
                    "who_kind": ("guideline_value" if gv else "health_based_value") if pick else "",
                    "ratio_is14543_to_is10500": PACKAGED_UG_L / lim if in_packaged else float("nan"),
                    "ratio_is10500_to_who": lim / float(pick["value_ug_l"]) if pick else float("nan"),
                    "note": ("WHO value is for the parent with its metabolites" if pick and "metabolites" in pick["entry"] else "")})
    return pd.DataFrame(out)
