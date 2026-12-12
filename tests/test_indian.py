import re
from pathlib import Path

import fitz
import pandas as pd
import pytest

from pws.indian import annex_d, fssai_generic, is10500, packaged_limits

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
LIMITS = {"Alachlor": 20, "Atrazine": 2, "Aldrin/ Dieldrin": 0.03, "Alpha HCH": 0.01, "Beta HCH": 0.04, "Butachlor": 125,
          "Chlorpyrifos": 30, "Delta HCH": 0.04, "2,4-D": 30, "DDT": 1, "Endosulfan": 0.4, "Ethion": 3,
          "Lindane (gamma-HCH)": 2, "Isoproturon": 9, "Malathion": 190, "Methyl parathion": 0.3, "Monocrotophos": 1, "Phorate": 2}


def _norm(t):
    t = re.sub(r"[\uf000-\uf0ff]", "", t)
    return " ".join(t.split())


def test_is10500_table5_has_the_18_rows_and_exact_limits():
    t = is10500()
    assert len(t) == 18 and dict(zip(t["pesticide"], t["limit_ug_l"].astype(float))) == LIMITS


def test_expansion_gives_active_keys_and_collapses_hch():
    t = is10500().set_index("pesticide")
    assert t.loc["Aldrin/ Dieldrin", "active_keys"] == ["aldrin", "dieldrin"]
    hch = {k for p in ("Alpha HCH", "Beta HCH", "Delta HCH", "Lindane (gamma-HCH)") for k in t.loc[p, "active_keys"]}
    assert hch == {"hch", "lindane"}
    keys = {k for ks in t["active_keys"] for k in ks}
    assert len(keys) == 17 and "parathion-methyl" in keys  # 18 rows, 17 actives (three HCH rows share one)


def test_annex_d_lists_the_same_names_and_marks_oxygen_analogues():
    a = annex_d()
    assert len(a) == 16
    inc = a.set_index("pesticide")["includes"]
    assert "oxygen analogue" in inc["Phorate"] and "oxygen analogue" in inc["Methyl parathion"] and "oxygen analogue" in inc["Malathion"]
    for name in ("Chlorpyrifos", "Monocrotophos", "Ethion", "Butachlor", "Isoproturon", "Alachlor", "Atrazine", "Endosulfan"):
        assert name in set(a["pesticide"])


def test_packaged_water_limits():
    g = fssai_generic()
    assert g["individual_ug_l"] == 0.1 and g["total_ug_l"] == 0.5 and g["wording"] == "generic"
    p = packaged_limits().set_index("instrument")
    assert p.loc["IS 14543:2024", "wording"] == "listed" and p.loc["FSSAI 2.10.8", "wording"] == "generic"


def test_mineral_water_list_wording_is_recorded():
    p = packaged_limits().set_index("instrument")
    assert p.loc["FSSAI 2.10.7 (list)", "wording"] == "below detectable limits"


@pytest.mark.parametrize("row", is10500().to_dict("records"), ids=lambda r: r["pesticide"])
def test_is10500_rows_match_the_archived_standard(row):
    pdf = RAW / "10500_2012_reaff2023_amd4.pdf"
    if not pdf.exists():
        pytest.skip("source not on this machine")
    page = _norm(fitz.open(pdf)[int(row["page"]) - 1].get_text())
    assert f"{row['roman']}) {_norm(row['standard_text'])} {row['limit_ug_l']}" in page


@pytest.mark.parametrize("row", annex_d().to_dict("records"), ids=lambda r: r["pesticide"])
def test_annex_d_rows_match_the_archived_standard(row):
    pdf = RAW / "14543_2024.pdf"
    if not pdf.exists():
        pytest.skip("source not on this machine")
    page = _norm(fitz.open(pdf)[int(row["page"]) - 1].get_text())
    m = re.search(rf"(?:^|\s){row['roman']}\) ", page)
    assert m, row["roman"]
    window = page[m.start():m.start() + 160]
    assert row["keyword"] in window
    if "oxygen analogue" in row["includes"]:
        assert "oxygen analogue" in window, row["pesticide"]


def test_packaged_limit_phrases_are_in_the_documents():
    files = {"FSSAI 2.10.7 (list)": "Chapter 2_10_BEVERAGES_Other than Dairy and Fruits  Vegetables based.pdf", "IS 14543:2024": "14543_2024.pdf", "FSSAI 2.10.8": "Chapter 2_10_BEVERAGES_Other than Dairy and Fruits  Vegetables based.pdf",
             "FSSAI 2.10.7": "Chapter 2_10_BEVERAGES_Other than Dairy and Fruits  Vegetables based.pdf"}
    for r in packaged_limits().to_dict("records"):
        pdf = RAW / files[r["instrument"]]
        if not pdf.exists():
            pytest.skip("source not on this machine")
        text = _norm(" ".join(p.get_text() for p in fitz.open(pdf)))
        assert _norm(r["phrase"]) in text, r["instrument"]
