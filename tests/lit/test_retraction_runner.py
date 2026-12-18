"""Phase 2 Task 8: the retraction runner over the records going to full text."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]


def runner():
    spec = importlib.util.spec_from_file_location("r16", ROOT / "src" / "16_retractions.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def setup(root):
    (root / "data/lit/screening").mkdir(parents=True)
    (root / "data/lit/search").mkdir(parents=True)
    pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "report:x"], "set": "search", "id": ["T1", "T2", "T3", "R"],
                  "route": ["full_text", "full_text", "exclude", "full_text"]}).to_csv(
        root / "data/lit/screening/ta_routes.csv", index=False)
    pd.DataFrame({"key": ["pmid:1", "pmid:2", "pmid:3", "report:x"], "origin": ["search"] * 3 + ["report"],
                  "pmid": ["1", "2", "3", ""], "doi": ["", "", "", ""]}).to_csv(root / "data/lit/search/records.csv",
                                                                                index=False)


def fake_check(records, get, today):
    verdict = {"pmid:1": "not_retracted", "pmid:2": "unreachable"}
    return pd.DataFrame([{"key": r["key"], "pmid": r["pmid"], "doi": r["doi"], "verdict": verdict[r["key"]],
                          "checked_on": today, "source": "pubmed", "signal": ""} for r in records])


def test_only_full_text_papers_checked_and_unreachable_kept(tmp_path, monkeypatch):
    setup(tmp_path)
    m = runner()
    monkeypatch.setattr(m, "check_all", fake_check)
    block = m.run(get=None, today="2026-12-19", root=tmp_path)
    assert sorted(block["key"]) == ["pmid:1", "pmid:2"]        # excluded records and reports are not checked
    assert m.excluded_as_retracted(tmp_path) == set()          # unreachable is not a retraction
    assert m.run(get=None, today="2026-12-19", root=tmp_path) is None   # one block per date
    with pytest.raises(ValueError):
        m.run(get=None, today="19-12-2026", root=tmp_path)


def test_retracted_is_excluded(tmp_path, monkeypatch):
    setup(tmp_path)
    m = runner()
    monkeypatch.setattr(m, "check_all", lambda r, g, t: fake_check(r, g, t).assign(
        verdict=["retracted", "not_retracted"]))
    m.run(get=None, today="2026-12-19", root=tmp_path)
    assert m.excluded_as_retracted(tmp_path) == {"pmid:1"}


def test_records_added_later_the_same_day_are_checked(tmp_path, monkeypatch):
    """Chased records reach full text after the day's first check: a second run that day checks only the new keys."""
    setup(tmp_path)
    m = runner()
    seen = []

    def check(records, get, today):
        seen.append(sorted(r["key"] for r in records))
        return pd.DataFrame([{"key": r["key"], "pmid": r["pmid"], "doi": r["doi"], "verdict": "not_retracted",
                              "checked_on": today, "source": "pubmed", "signal": ""} for r in records])
    monkeypatch.setattr(m, "check_all", check)
    m.run(get=None, today="2026-12-19", root=tmp_path)
    routes = pd.read_csv(tmp_path / "data/lit/screening/ta_routes.csv", dtype=str)
    pd.concat([routes, pd.DataFrame({"key": ["pmid:4"], "set": "chase", "id": ["C1"], "route": ["full_text"]})]).to_csv(
        tmp_path / "data/lit/screening/ta_routes.csv", index=False)
    recs = pd.read_csv(tmp_path / "data/lit/search/records.csv", dtype=str, keep_default_na=False)
    pd.concat([recs, pd.DataFrame({"key": ["pmid:4"], "origin": ["chase"], "pmid": ["4"], "doi": [""]})]).to_csv(
        tmp_path / "data/lit/search/records.csv", index=False)
    block = m.run(get=None, today="2026-12-19", root=tmp_path)
    assert list(block["key"]) == ["pmid:4"] and seen[-1] == ["pmid:4"]
    assert m.run(get=None, today="2026-12-19", root=tmp_path) is None
    table = pd.read_csv(tmp_path / "data/lit/retractions.csv", dtype=str)
    assert sorted(table["key"]) == ["pmid:1", "pmid:2", "pmid:4"]
