"""Data feeding the figures (so tests can tie every plotted value to its CSV cell)."""
import pandas as pd

STATES = ("is10500_named", "who_assessed_any", "gap_neither")


def fig1_data(share):
    """state -> DataFrame[year, lower_pct, upper_pct, provisional] for the three plotted states."""
    return {s: share[share["state"] == s][["year", "lower_pct", "upper_pct", "provisional"]].reset_index(drop=True) for s in STATES}


def fig2_data(table3):
    """The 18 rows with numeric limits (blank WHO cells become NaN)."""
    t = table3.copy()
    for c in ("is10500_ug_l", "is14543_ug_l", "who_gv_ug_l", "who_hbv_ug_l"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    return t[["pesticide", "indian_status", "is10500_ug_l", "is14543_ug_l", "who_gv_ug_l", "who_hbv_ug_l"]]
