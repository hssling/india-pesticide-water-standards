"""Phase 2 Task 4: the search runner checks the registered strings and the stop rule before it retrieves anything."""
import hashlib
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from pws.lit.queries import build_queries
from pws.lit.rules import STOP_RULE_RECORDS, stop_rule
from pws.lit.search import Record

ROOT = Path(__file__).resolve().parents[2]
REGISTERED = {"measured_pubmed": "241c7000d48eec6f", "measured_europepmc": "900a6b7f04739918"}


def load_runner():
    spec = importlib.util.spec_from_file_location("search13", ROOT / "src" / "13_search.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stop_rule():
    assert STOP_RULE_RECORDS == 1000
    assert stop_rule({"pubmed": 600, "europepmc": 401}, None) is True
    assert stop_rule({"pubmed": 600, "europepmc": 401}, 1001) is False
    assert stop_rule({"pubmed": 600, "europepmc": 401}, 1000) is True      # acknowledging a different count does not count
    assert stop_rule({"pubmed": 149, "europepmc": 342}, None) is False
    assert stop_rule({"pubmed": 500, "europepmc": 500}, None) is False     # exactly 1,000 is not more than 1,000


def test_registered_hashes():
    q = build_queries(ROOT / "data" / "search" / "measured_water.yaml")
    for key, digest in REGISTERED.items():
        assert hashlib.sha256(q[key].encode("utf-8")).hexdigest()[:16] == digest
    assert load_runner().REGISTERED_HASHES == REGISTERED


def _rec(pmid, title, source):
    return Record(f"pmid:{pmid}", pmid, "", title, "2015", "J", "abstract text", {source}, "eng", "", ())


class Calls:
    def __init__(self, counts):
        self.counts, self.searched = counts, []

    def pubmed_count(self, query):
        return self.counts["pubmed"]

    def europepmc_count(self, query):
        return self.counts["europepmc"]

    def search_pubmed(self, query):
        self.searched.append("pubmed")
        return [_rec("1", "A", "pubmed"), _rec("2", "B", "pubmed")]

    def search_europepmc(self, query):
        self.searched.append("europepmc")
        return [_rec("2", "B", "europepmc"), _rec("3", "C", "europepmc")]


def test_search_runner_stops_before_retrieval(tmp_path):
    runner, calls = load_runner(), Calls({"pubmed": 700, "europepmc": 500})
    assert runner.main(["2026-12-19"], calls=calls, root=tmp_path) == 3
    assert calls.searched == []
    assert not (tmp_path / "data" / "lit" / "search" / "records.csv").exists()
    log = pd.read_csv(tmp_path / "outputs" / "lit" / "search_log.csv", dtype=str)
    assert sorted(log["hit_count"].astype(int)) == [500, 700] and set(log["retrieved"]) == {"0"}


def test_search_runner_acknowledged_and_writes_pool(tmp_path):
    runner, calls = load_runner(), Calls({"pubmed": 2, "europepmc": 2})
    assert runner.main(["2026-12-19"], calls=calls, root=tmp_path) == 0
    assert calls.searched == ["pubmed", "europepmc"]
    pool = pd.read_csv(tmp_path / "data" / "lit" / "search" / "records.csv", dtype=str, keep_default_na=False)
    assert sorted(pool["key"]) == ["pmid:1", "pmid:2", "pmid:3"] and set(pool["origin"]) == {"search"}
    assert "abstract" not in pool.columns
    raw = (tmp_path / "data_raw" / "lit" / "search" / "records.jsonl").read_text(encoding="utf-8")
    assert "abstract text" in raw
    big = Calls({"pubmed": 900, "europepmc": 200})
    assert runner.main(["2026-12-19", "--author-saw-count", "1100"], calls=big, root=tmp_path) == 0


def test_search_runner_refuses_a_bad_date(tmp_path):
    with pytest.raises(ValueError):
        load_runner().main(["19-12-2026"], calls=Calls({"pubmed": 1, "europepmc": 1}), root=tmp_path)
