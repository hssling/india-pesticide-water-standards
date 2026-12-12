"""Table 1 (coverage counts) over the registered non-biological actives (study 32)."""
import pandas as pd

REGIMES = ("is10500", "annexd", "fssai", "who")


def registered_view(cov):
    """The 346 registered non-biological keys (the plan's Table 1 population)."""
    return cov[(cov["on_registered"].astype(str) == "True") & (cov["kind"] != "biological")].copy()


def _overlap_state(r):
    named = r["is10500"] == "named_limit"
    who = r["who"]
    if named:
        if who == "guideline_value":
            return "named_and_who_guideline_value"
        if who in ("excluded", "no_value_established"):
            return "named_and_who_excluded_or_no_value"
        return "named_and_who_other"
    return "who_assessed_not_named" if who != "not_covered" else "neither"


def table1(cov):
    """Rows: regime, state, n_keys, n_families (registered non-biological keys and their coverage families)."""
    reg = registered_view(cov)
    rows = []
    for regime in REGIMES:
        for state, g in reg.groupby(regime):
            rows.append({"regime": regime, "state": state, "n_keys": len(g), "n_families": g["family"].nunique()})
    reg["overlap"] = reg.apply(_overlap_state, axis=1)
    for state, g in reg.groupby("overlap"):
        rows.append({"regime": "overlap", "state": state, "n_keys": len(g), "n_families": g["family"].nunique()})
    return pd.DataFrame(rows)
