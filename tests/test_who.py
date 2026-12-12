import re
from pathlib import Path

import fitz
import pytest

from pws.who import entries, strongest

ROOT = Path(__file__).resolve().parents[1]
CHEM = ROOT / "data_raw" / "who_gdwq4_3add_chemical_aspects.pdf"
FULL = ROOT / "data_raw" / "who_gdwq4_3add_full.pdf"
GV = {"Alachlor": 20, "Aldicarb and its sulfoxide and sulfone metabolites": 10, "Aldrin and dieldrin": 0.03,
      "Atrazine and its chloro-s-triazine metabolites": 100, "Carbofuran": 7, "Chlordane": 0.2, "Chlorotoluron": 30,
      "Chlorpyrifos": 30, "Cyanazine": 0.6, "2,4-D": 30, "2,4-DB": 90, "1,2-Dibromo-3-chloropropane": 1,
      "1,2-Dibromoethane": 0.4, "1,2-Dichloropropane": 40, "1,3-Dichloropropene": 20, "Dichlorprop": 100, "Dimethoate": 6,
      "Endrin": 0.6, "Fenoprop": 9, "Hydroxyatrazine": 200, "Isoproturon": 9, "Lindane": 2, "Mecoprop": 10,
      "Methoxychlor": 20, "Metolachlor": 10, "Molinate": 6, "Pendimethalin": 20, "Simazine": 2, "2,4,5-T": 9,
      "Terbuthylazine": 7, "Trifluralin": 20}


def _lines(pdf, page):
    rows = {}
    for x in fitz.open(pdf)[page - 1].get_text("words"):
        rows.setdefault(round(x[1] / 3), []).append((x[0], x[4]))
    return [" ".join(t for _, t in sorted(rows[y])) for y in sorted(rows)]


def test_table_8_14_values():
    e = entries()
    t = e[e["table"] == "8.14"]
    assert dict(zip(t["entry"], t["value_ug_l"].astype(float))) == GV
    assert e[e["entry"] == "DDT and metabolites"].iloc[0]["value_ug_l"] == 1
    assert set(t.loc[t["remarks"] == "provisional", "entry"]) == {"1,2-Dibromoethane", "1,2-Dichloropropane"}


def test_counts_per_table():
    e = entries()
    base = e[e["state"] != "health_based_value_only"]
    assert (base["table"] == "8.12").sum() == 25 and (base["table"] == "8.13").sum() == 16 and (base["table"] == "8.18").sum() == 8


def test_pyriproxyfen_strongest_state_is_no_value_and_both_entries_kept():
    e = entries()
    p = e[e["entry"].str.lower() == "pyriproxyfen"]
    assert sorted(p["table"]) == ["8.12", "8.18"] and strongest(p["state"]) == "no_value_established"


def test_precedence():
    assert strongest(["excluded", "guideline_value"]) == "guideline_value"
    assert strongest(["no_value_established", "health_based_value_only"]) == "health_based_value_only"
    assert strongest(["excluded"]) == "excluded" and strongest([]) == "not_covered"


def test_health_based_values_become_their_own_state_for_table_8_13_chemicals():
    e = entries()
    mp = e[e["entry"] == "Methyl parathion"]
    assert set(mp["state"]) == {"no_value_established", "health_based_value_only"}
    assert float(mp[mp["state"] == "health_based_value_only"].iloc[0]["value_ug_l"]) == 9
    assert strongest(mp["state"]) == "health_based_value_only"
    assert strongest(e[e["entry"] == "Propanil"]["state"]) == "no_value_established"
    assert float(e[(e["entry"] == "Malathion") & (e["state"] == "health_based_value_only")].iloc[0]["value_ug_l"]) == 900


def test_metabolite_and_group_rows_are_flagged_and_biologicals_marked():
    e = entries().set_index("entry")
    for name in ("Ethylene thiourea", "DDT and metabolites", "Atrazine and its chloro-s-triazine metabolites", "Hydroxyatrazine",
                 "Aldrin and dieldrin", "Glyphosate and AMPA", "Hexachlorocyclohexanes (mixed isomers)"):
        assert bool(e.loc[name].iloc[0]["metabolite_or_group"] if hasattr(e.loc[name], "iloc") and e.loc[name].ndim > 1
                    else e.loc[name]["metabolite_or_group"]), name
    assert bool(e.loc["Bacillus thuringiensis israelensis (Bti)"]["biological"])


@pytest.mark.parametrize("entry,value", list(GV.items()), ids=list(GV))
def test_table_8_14_rows_match_the_document(entry, value):
    if not CHEM.exists():
        pytest.skip("source not on this machine")
    row = entries().query("table == '8.14' and entry == @entry").iloc[0]
    lines = _lines(CHEM, int(row["page"]))
    first = entry.split(" and ")[0] if entry.startswith(("Aldicarb", "Atrazine")) else entry
    hit = [ln for ln in lines if ln.replace("-", "").startswith(first.replace("-", "")[:8].rstrip()) or ln.startswith(first[:8])]
    assert any(re.search(rf"(^|\s){re.escape(row['printed_value'])}(\s|$)", ln) for ln in hit), (entry, hit)


def test_every_listed_entry_appears_on_its_page():
    if not CHEM.exists():
        pytest.skip("source not on this machine")
    e = entries()
    for r in e[e["table"].isin(["8.12", "8.13", "8.18"])].drop_duplicates(["entry", "table"]).to_dict("records"):
        text = re.sub(r"\s+", " ", fitz.open(CHEM)[int(r["page"]) - 1].get_text())
        key = "israelensis" if "Bti" in r["entry"] else r["entry"].split(" (")[0]
        assert key.lower() in text.lower(), (r["table"], r["entry"])


def test_health_based_phrases_are_on_the_cited_pages():
    if not FULL.exists():
        pytest.skip("source not on this machine")
    import pandas as pd
    hb = pd.read_csv(ROOT / "data" / "who_health_based.csv")
    doc = fitz.open(FULL)
    for r in hb.to_dict("records"):
        t = re.sub(r"\s+", " ", doc[int(r["page_full_document"]) - 1].get_text()).replace("μ", "µ")
        assert r["phrase"] in t, r["entry"]
