"""Phase 3 Task 1: the supplement workbook of the measured layer (outputs/lit/supp_S2.xlsx)."""
import importlib.util
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("supp", ROOT / "src" / "27_supplement.py")
supp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supp)
ORDER = ["S2.1_search", "S2.2_included", "S2.3_rows", "S2.4_appraisal", "S2.5_ft_excluded", "S2.6_not_retrieved",
         "S2.7_unmatched", "S2.8_tables", "S2.9_states", "S2.10_checks", "S2.11_corrections",
         "S2.12_concentrations", "S2.13_above_is10500"]


@pytest.fixture(scope="module")
def s():
    return supp.sheets(ROOT)


def _csv(p):
    return pd.read_csv(ROOT / p, dtype=str, keep_default_na=False)


def test_sheet_order_and_names(s):
    assert list(s) == ORDER and all(len(n) < 31 for n in s)


def test_included_matches_studies(s):
    assert len(s["S2.2_included"]) == 31
    assert sorted(s["S2.2_included"]["study_id"]) == sorted(_csv("data/lit/extraction/studies.csv")["study_id"])
    assert (s["S2.2_included"]["first_author"] != "").all()


def test_rows_sheet_has_every_row_and_no_raw_text_columns(s):
    rows = s["S2.3_rows"]
    assert len(rows) == 701
    assert not {"abstract", "text", "note", "set", "key", "tested_keys"} & set(rows.columns)


def test_excluded_reasons_are_codes(s):
    codes = re.search(r"CODES\n```\n(.*?)```", (ROOT / "docs/prompts/ft_extract.md").read_text(encoding="utf-8"), re.S).group(1).split()
    assert set(s["S2.5_ft_excluded"]["reason"]) <= set(codes) - {"full_text_not_retrieved"}


def test_counts_tie_to_prisma(s):
    p = _csv("outputs/lit/prisma.csv").set_index("stage")["n"].astype(int)
    assert len(s["S2.5_ft_excluded"]) == p["assessed"] - p["included_studies"]
    assert len(s["S2.6_not_retrieved"]) == p["not_retrieved"]


def test_every_listed_paper_has_an_author(s):
    for n in ("S2.2_included", "S2.5_ft_excluded", "S2.6_not_retrieved"):
        assert (s[n]["first_author"] != "").all(), n


def test_record_corrections_applied(s):
    inc = s["S2.2_included"].set_index("study_id")
    assert inc.loc["doi:10.29369/ijrbat.2014.02.i.0020", "first_author"] == "Bhimte"


def test_concentration_sheets_match_outputs():
    s = supp.sheets(ROOT)
    t4 = pd.read_csv(ROOT / "outputs/lit/table4.csv", dtype=str, keep_default_na=False)
    assert (s["S2.12_concentrations"]["water"] == "drinking").sum() == len(t4)
    assert len(s["S2.13_above_is10500"]) == len(pd.read_csv(ROOT / "outputs/lit/above_rows.csv"))
