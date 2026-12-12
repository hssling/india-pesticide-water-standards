"""Comparison of the limits for the pesticides named in IS 10500 Table 5 (study 32, Table 3).

One row per Table 5 row. IS 14543 and FSSAI apply 0.1 ug/L to each Annex D pesticide. WHO columns use the numeric WHO states for the
named parent, in separate columns for the guideline value and the health-based value (the ratio to WHO uses the guideline value; a health-based ratio is
given apart). A WHO group row (atrazine with its metabolites) is noted.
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
        lim = float(r["limit_ug_l"])
        in_packaged = fam in ad
        g = float(gv[0]["value_ug_l"]) if gv else float("nan")
        h = float(hb[0]["value_ug_l"]) if hb else float("nan")
        group = any("metabolites" in x["entry"] for x in (gv or hb))
        out.append({"pesticide": r["pesticide"], "family": fam, "is10500_ug_l": lim,
                    "is14543_ug_l": PACKAGED_UG_L if in_packaged else float("nan"),
                    "who_gv_ug_l": g, "who_hbv_ug_l": h,
                    "ratio_is14543_to_is10500": PACKAGED_UG_L / lim if in_packaged else float("nan"),
                    "ratio_is10500_to_who_gv": lim / g if gv else float("nan"),
                    "ratio_is10500_to_who_hbv": lim / h if hb else float("nan"),
                    "note": "WHO value is for the parent with its metabolites" if group else ""})
    return pd.DataFrame(out)
