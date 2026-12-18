"""Phase 2 Task 10 (code step): one level of reference chasing through OpenAlex (DEV-6)."""
import importlib.util
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def runner():
    spec = importlib.util.spec_from_file_location("ch19", ROOT / "src" / "19_chase.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


WORKS = {
    "pmid:1": {"referenced_works": ["https://openalex.org/W10", "https://openalex.org/W11", "https://openalex.org/W12"]},
    "pmid:3": {"referenced_works": ["https://openalex.org/W13", "https://openalex.org/W14", "https://openalex.org/W15"]},
    "pmid:2": {"referenced_works": ["https://openalex.org/W11"]},
    "pmid:9": {"referenced_works": ["https://openalex.org/W99"]},
}
DETAIL = {
    "W10": {"id": "https://openalex.org/W10", "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/500"},
            "doi": None, "title": "Endosulfan in well water of Punjab, India", "publication_year": 2012, "language": "en",
            "abstract_inverted_index": {"Wells": [0], "tested": [1]},
            "authorships": [{"author": {"display_name": "Asha Rao"}}], "primary_location": {"source": {"display_name": "J"}}},
    "W11": {"id": "https://openalex.org/W11", "ids": {}, "doi": "https://doi.org/10.1/KNOWN", "title": "Known",
            "publication_year": 2010, "language": "en", "abstract_inverted_index": None, "authorships": []},
    "W12": {"id": "https://openalex.org/W12", "ids": {}, "doi": None, "title": "No id", "publication_year": 2009,
            "language": "en", "abstract_inverted_index": None, "authorships": []},
    "W13": {"id": "https://openalex.org/W13", "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/600"}, "doi": None,
            "title": "Deep learning for crop yield", "publication_year": 2020, "language": "en",
            "abstract_inverted_index": None, "authorships": []},
    "W14": {"id": "https://openalex.org/W14", "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/700"}, "doi": None,
            "title": "DDT in groundwater of Delhi", "publication_year": 1996, "language": "en",
            "abstract_inverted_index": None, "authorships": []},
    "W15": {"id": "https://openalex.org/W15", "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/800"}, "doi": None,
            "title": "A survey of wells", "publication_year": 2015, "language": "en",
            "abstract_inverted_index": {"Lindane": [0], "in": [1], "groundwater": [2], "of": [3], "Assam": [4]},
            "authorships": []},
}


def fake_get(url):
    if "/works/" in url:
        key = url.split("/works/")[1].split("?")[0]
        return WORKS.get(key, {"referenced_works": []})
    ids = url.split("openalex:")[1].split("&")[0].split("|")
    return {"results": [DETAIL[i] for i in ids if i in DETAIL], "meta": {"count": len(ids)}}


def setup(root):
    for d in ("data/lit/search", "data/lit/screening", "data/lit/extraction", "data_raw/lit/search", "outputs/lit"):
        (root / d).mkdir(parents=True, exist_ok=True)
    rec = pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:9", "doi:10.1/known"], "origin": ["search", "search", "chase", "search"],
                        "pmid": ["1", "2", "9", ""], "doi": ["", "", "", "10.1/known"], "title": "t", "year": "2015"})
    rec.to_csv(root / "data/lit/search/records.csv", index=False)
    with open(root / "data_raw/lit/search/records.jsonl", "w", encoding="utf-8") as fh:
        for r in rec.to_dict("records"):
            fh.write(json.dumps({**r, "abstract": ""}) + "\n")
    pd.DataFrame({"key": ["pmid:2", "pmid:3"], "set": ["search", "search"], "route": ["chase", "chase"]}).to_csv(
        root / "data/lit/screening/ta_routes.csv", index=False)
    pd.DataFrame({"key": ["pmid:1", "pmid:9"], "set": ["search", "chase"], "final_decision": ["include", "include"],
                  "final_reason": ["", ""]}).to_csv(root / "data/lit/extraction/ft_decisions.csv", index=False)


def test_chase_one_level_only(tmp_path):
    setup(tmp_path)
    runner().main([], root=tmp_path, get=fake_get)
    log = pd.read_csv(tmp_path / "outputs/lit/chase_log.csv", dtype=str)
    assert set(log["source"]) == {"pmid:1", "pmid:2", "pmid:3"}        # pmid:9 came from chasing: never chased


def test_known_keys_dropped(tmp_path):
    setup(tmp_path)
    runner().main([], root=tmp_path, get=fake_get)
    rec = pd.read_csv(tmp_path / "data/lit/search/records.csv", dtype=str, keep_default_na=False)
    new = rec[rec["origin"] == "chase"]
    assert "pmid:500" in set(new["key"]) and "doi:10.1/known" not in set(new["key"][new["key"] != "doi:10.1/known"])
    assert (rec["key"] == "doi:10.1/known").sum() == 1
    lines = [json.loads(x) for x in open(tmp_path / "data_raw/lit/search/records.jsonl", encoding="utf-8")]
    line = next(x for x in lines if x["key"] == "pmid:500")
    assert line["abstract"] == "Wells tested" and line["authors"] == "Rao"


def test_no_identifier_counted(tmp_path):
    setup(tmp_path)
    runner().main([], root=tmp_path, get=fake_get)
    log = pd.read_csv(tmp_path / "outputs/lit/chase_log.csv").set_index("source")
    assert log.loc["pmid:1", "references"] == 3 and log.loc["pmid:1", "without_identifier"] == 1
    assert log.loc["pmid:1", "new"] == 1 and log.loc["pmid:2", "new"] == 0


def test_concept_filter(tmp_path):
    """DEV-9: a chased record is screened only if it is from 2000 on and its title or abstract carries the registered
    water AND India AND pesticide terms; the others are counted, not added."""
    setup(tmp_path)
    runner().main([], root=tmp_path, get=fake_get)
    rec = pd.read_csv(tmp_path / "data/lit/search/records.csv", dtype=str, keep_default_na=False)
    chased = set(rec.loc[rec["origin"] == "chase", "key"])
    assert {"pmid:500", "pmid:800"} <= chased                  # title match; abstract match
    assert not {"pmid:600", "pmid:700"} & chased               # off topic; before 2000
    log = pd.read_csv(tmp_path / "outputs/lit/chase_log.csv").set_index("source")
    assert log.loc["pmid:3", "new"] == 3 and log.loc["pmid:3", "kept"] == 1
