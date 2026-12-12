import re
import subprocess
from pathlib import Path

import pandas as pd

from pws.coverage import coverage
from pws.consumption import _family
from pws.indian import annex_d, is10500
from pws.universe import family_of, parent_key, resolve
from pws.who import entries

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
SYN = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
UNI = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
AL = pd.read_csv(D / "aliases.csv")
EM = pd.read_csv(D / "who_entry_map.csv", keep_default_na=False)
AV = pd.read_csv(D / "assess_via.csv")
FAMS = {parent_key(k, SYN) for k in UNI["active_key"]}
KNOWN = FAMS | set(SYN["iso_name"].str.lower()) | set(SYN["parent_for_mrl"].str.lower())
METABOLITE_ROWS = {"Ethylene thiourea", "Hydroxyatrazine"}
SYNONYM_ONLY = {"1,2-Dichloropropane", "Methamidophos"}  # in the synonym table as a component or metabolite, not register actives
SPECIAL = {"Toxaphene": "camphechlor", "Chlorobenzilate": "chlorbenzilate", "1,2-Dibromo-3-chloropropane": "dibromochloropropane",
           "1,2-Dibromoethane": "ethylene dibromide", "Methyl parathion": "parathion-methyl",
           "Hexachlorocyclohexanes (mixed isomers)": "hch", "Bacillus thuringiensis israelensis (Bti)": "bacillus thuringiensis var. israelensis",
           "Glyphosate and AMPA": "glyphosate", "Heptachlor and heptachlor epoxide": "heptachlor", "Aldrin and dieldrin": "aldrin;dieldrin",
           "DDT and metabolites": "ddt", "Atrazine and its chloro-s-triazine metabolites": "atrazine",
           "Aldicarb and its sulfoxide and sulfone metabolites": "aldicarb"}


def test_who_tables_and_entry_map_have_the_same_entries():
    assert set(entries()["entry"]) == set(EM["entry"])


def test_metabolite_rows_map_to_no_active():
    emap = dict(zip(EM["entry"], EM["active_keys"]))
    for e in METABOLITE_ROWS:
        assert emap[e] == "", e


def test_every_mapped_key_is_a_known_active_or_parent():
    for k in (k for v in EM["active_keys"] for k in v.split(";") if k):
        assert k in KNOWN, k


def test_each_entry_maps_to_the_key_its_name_resolves_to_unless_listed():
    emap = dict(zip(EM["entry"], EM["active_keys"]))
    for entry, key in emap.items():
        if entry in METABOLITE_ROWS:
            continue
        if entry in SPECIAL:
            assert key == SPECIAL[entry], entry
            continue
        expected = resolve(entry, SYN, AL) or (entry.lower() if entry.lower() in FAMS else "")
        if key:
            assert key == expected, (entry, key, expected)
        else:
            assert entry in SYNONYM_ONLY or (not expected and entry.lower() not in FAMS), (entry, "unmapped but a register active")


def test_blank_mapped_entries_are_not_in_the_register_universe_or_synonym_table():
    for r in EM[EM["active_keys"] == ""].to_dict("records"):
        if r["entry"] in METABOLITE_ROWS:
            continue
        assert r["entry"] in SYNONYM_ONLY or r["entry"].lower() not in FAMS, r["entry"]
        assert not set(UNI["active_key"]) & {r["entry"].lower()}, r["entry"]


def test_assess_via_has_exactly_the_reasoned_rows():
    assert list(AV["active_key"]) == ["alpha-cypermethrin"] and list(AV["via_key"]) == ["cypermethrin"] and AV["reason"].str.len().gt(10).all()


def test_is10500_and_annex_d_family_sets_are_equal_and_every_expansion_key_is_known():
    a = {parent_key(k, SYN) for ks in is10500()["active_keys"] for k in ks}
    b = {parent_key(k, SYN) for ks in annex_d()["active_keys"] for k in ks}
    assert a == b and a <= FAMS and len(a) == 17
    ad = dict(zip(pd.read_csv(D / "annexd_expansion.csv")["row_name"], pd.read_csv(D / "annexd_expansion.csv")["active_keys"]))
    assert ad["Methyl parathion"] == "parathion-methyl" and ad["Phorate"] == "phorate" and ad["Lindane (gamma-HCH)"] == "lindane"
    ge = pd.read_csv(D / "group_expansion.csv")
    assert dict(zip(ge["row_name"], ge["active_key"]))["Phorate"] == "phorate"


def test_printed_value_equals_the_numeric_value_for_every_numeric_entry():
    e = entries()
    e = e[e["state"] == "guideline_value"]
    for r in e.to_dict("records"):
        printed = float(re.match(r"[\d.]+", r["printed_value"]).group(0))
        assert printed == float(r["value_ug_l"]), (r["entry"], r["printed_value"], r["value_ug_l"])


def test_family_and_via_helper_agree_between_coverage_and_consumption():
    assert family_of("alpha-cypermethrin", SYN, AV) == "cypermethrin"
    ovr = pd.read_csv(D / "dppqs_name_overrides.csv")
    c = coverage(UNI, SYN, is10500(), annex_d(), entries(), EM, AV).set_index("active_key")
    assert _family("Alphamethrin", SYN, ovr, AL, AV) == c.loc["alpha-cypermethrin", "family"] == "cypermethrin"
    for k in ("glyphosate-ammonium", "2,4-d-ethyl", "chlorpyrifos", "hch"):
        assert c.loc[k, "family"] == family_of(k, SYN, AV)


def test_family_limit_is_the_lowest_named_limit_in_the_family():
    c = coverage(UNI, SYN, is10500(), annex_d(), entries(), EM, AV).set_index("active_key")
    assert float(c.loc["hch", "is10500_ug_l"]) == 0.01 and float(c.loc["aldrin", "is10500_ug_l"]) == 0.03


def test_ethylene_dibromide_is_assessed_by_who():
    c = coverage(UNI, SYN, is10500(), annex_d(), entries(), EM, AV).set_index("active_key")
    assert c.loc["ethylene dibromide", "who"] == "guideline_value" and float(c.loc["ethylene dibromide", "who_value_ug_l"]) == 0.4


def test_no_tracked_file_carries_bis_footer_text_or_the_downloaders_ip():
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.splitlines()
    pat = re.compile(r"BSB Edge|Charitable Trust|Tumakuru|hssling@|\b152\.57\.\d+\.\d+\b", re.I)
    for f in files:
        if f.endswith((".csv", ".md", ".py", ".json", ".cff", ".yaml", ".txt", ".ini")) and f not in ("tests/test_data_integrity.py", "tests/test_indian.py", "tests/test_supplement.py"):
            assert not pat.search((ROOT / f).read_text(encoding="utf-8", errors="ignore")), f
