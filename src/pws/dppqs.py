# Copied from study 30 (india-highly-hazardous-pesticides, tag v1.0.0, src/hhp/dppqs.py), unchanged.
"""Read the DPPQS pesticide-wise consumption table (adapted from study 29, src/caz/dppqs.py, tag v1.0.0).

Adds a `section` field: rows before the "Total Chemical pesticides" line are chemical, rows after it are bio.
"""
import re

import openpyxl
import pandas as pd

YEAR = re.compile(r"^(\d{4}-\d{2})\s*(\*?)$")
PROVISIONAL = "2025-26"  # the source marks it as taken from kharif-season inputs


def read_table(path):
    """One row per table row and year. A blank, "NR" or other text cell is not reported, which is not zero."""
    rows = list(openpyxl.load_workbook(path, data_only=True).active.iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if "Pesticides" in [str(c).strip() for c in r])
    years = {j: m for j, c in enumerate(rows[head]) if (m := YEAR.match(str(c).strip()))}
    name_at = [str(c).strip() for c in rows[head]].index("Pesticides")
    out, section = [], "chemical"
    for number, row in enumerate(rows[head + 1:], head + 2):
        label = str(row[name_at] or "").strip()
        if label.lower().startswith("total chemical"):
            section = "bio"
            continue
        if not str(row[0]).strip().rstrip(".").isdigit() or not label:
            continue
        for j, match in years.items():
            try:
                value, reported = float(row[j]), True
            except (TypeError, ValueError):
                value, reported = float("nan"), False
            out.append({"row": number, "name": label, "group": str(row[name_at + 1] or ""), "section": section,
                        "year": match[1], "value": value, "reported": reported,
                        "provisional": bool(match[2]) or match[1] == PROVISIONAL})
    return pd.DataFrame(out)
