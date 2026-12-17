from pathlib import Path

import pytest

from pws.lit.queries import build_queries

YAML = Path(__file__).resolve().parents[2] / "data" / "search" / "measured_water.yaml"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("no network call may be made while building queries")
    monkeypatch.setattr("pws.lit.fetch.http_get", refuse)
    monkeypatch.setattr("pws.lit.fetch.http_post", refuse)


@pytest.fixture
def q():
    return build_queries(YAML)


def test_two_registered_searches_and_handsearch_targets(q):
    assert set(q) == {"measured_pubmed", "measured_europepmc", "handsearch_targets"}
    srcs = [t["source"] for t in q["handsearch_targets"]]
    assert any("CGWB" in s for s in srcs) and any("CPCB" in s for s in srcs)
    assert all("no OCR" in t["rule"] for t in q["handsearch_targets"])


@pytest.mark.parametrize("term", ['"drinking water"', "groundwater", '"ground water"', '"well water"', '"tube well"',
                                  "borewell", '"hand pump"', '"tap water"', '"bottled water"', '"packaged water"',
                                  '"river water"', '"lake water"', '"reservoir water"', '"surface water"'])
def test_water_block(q, term):
    assert term in q["measured_pubmed"] and term in q["measured_europepmc"]


@pytest.mark.parametrize("term", ["pesticide*", "insecticide*", "herbicide*", "fungicide*", "organochlorine*",
                                  "organophosphate*", "carbamate*", "pyrethroid*", "neonicotinoid*", "triazine*"])
def test_pesticide_block(q, term):
    assert term + "[tiab]" in q["measured_pubmed"] and "TITLE_ABS:" + term in q["measured_europepmc"]


def test_mesh_india_measurement_and_date(q):
    pm, ep = q["measured_pubmed"], q["measured_europepmc"]
    assert '"Pesticides"[Mesh]' in pm and 'MESH:"Pesticides"' in ep
    assert "India[tiab]" in pm and '"Tamil Nadu"[tiab]' in pm and '"India"[Mesh]' in pm
    for term in ("residue*", "concentration*", "detect*", "monitor*", "contamina*", "occurrence"):
        assert term + "[tiab]" in pm
    assert '"2000/01/01"[dp]' in pm and "PUB_YEAR:[2000 TO" in ep


def test_four_blocks_are_joined_by_and_and_no_language_or_affiliation_filter(q):
    for s in (q["measured_pubmed"], q["measured_europepmc"]):
        assert s.count(") AND (") == 4
        low = s.lower()
        assert "english" not in low and "[la]" not in low and "lang:" not in low
        assert "[ad]" not in low and "aff:" not in low


def test_every_is10500_active_and_class_abbreviation_is_searched(q):
    for term in ('"methyl parathion"', '"2,4-D"', "OCPs", "OPPs", "BHC", "heptachlor", "methoxychlor", "ethion", "phorate",
                 "butachlor", "alachlor", "isoproturon"):
        assert term + "[tiab]" in q["measured_pubmed"], term
