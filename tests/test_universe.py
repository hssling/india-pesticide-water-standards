from pathlib import Path

import pandas as pd

from pws.universe import families, parent_key, registered_families, registered_set, resolve

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"
SYN = pd.read_csv(D / "study24" / "pesticide_synonyms.csv", keep_default_na=False)
UNI = pd.read_csv(D / "study30" / "universe.csv", keep_default_na=False)
AL = pd.read_csv(D / "aliases.csv")


def test_parent_key_uses_parent_for_mrl_or_the_key_itself():
    assert parent_key("glyphosate-ammonium", SYN) == "glyphosate"
    assert parent_key("2,4-d-ethyl", SYN) == "2,4-d"
    assert parent_key("chlorpyrifos", SYN) == "chlorpyrifos"
    assert parent_key("not in the table", SYN) == "not in the table"


def test_a_printed_parent_resolves_to_the_family_of_the_registered_salts():
    assert resolve("Glyphosate", SYN, AL) == "glyphosate"
    assert "glyphosate" in registered_families(UNI, SYN)
    assert resolve("Glyphosate Ammonium Salt", SYN, AL) == "glyphosate"
    assert resolve("2,4-D Ethyl Ester", SYN, AL) == "2,4-d" and resolve("2, 4-D Sodium", SYN, AL) == "2,4-d"


def test_unlisted_name_is_not_guessed():
    assert resolve("Unlisted Compound 5% EC", SYN, AL) is None


def test_hch_isomers_alias_to_hch_and_lindane_stays_separate():
    assert resolve("Alpha HCH", SYN, AL) == "hch" and resolve("beta-HCH", SYN, AL) == "hch"
    assert resolve("Gamma-HCH", SYN, AL) == "lindane" and resolve("Lindane (Gamma-HCH)", SYN, AL) == "lindane"
    assert resolve("Hexachlorocyclohexanes (mixed isomers)", SYN, AL) == "hch"


def test_registered_set_is_the_346_non_biological_registered_keys():
    r = registered_set(UNI)
    assert len(r) == 346 and "glyphosate-ammonium" in r and "dichlorvos" not in r
    assert not set(UNI.loc[UNI["kind"] == "biological", "active_key"]) & r


def test_families_group_members_without_double_counting():
    f = families(UNI, SYN)
    assert set(f["glyphosate"]) == {"glyphosate-ammonium", "glyphosate-isopropylammonium", "glyphosate-potassium"}
    assert sum(len(v) for v in f.values()) == len(UNI)
