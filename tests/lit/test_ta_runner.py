"""Phase 2 Task 6: title-and-abstract batches, strict collection, routes and agreement."""
import csv
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]


def runner():
    spec = importlib.util.spec_from_file_location("ta15", ROOT / "src" / "15_ta_batches.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pool(root, records):
    raw = root / "data_raw" / "lit" / "search"
    raw.mkdir(parents=True)
    with open(raw / "records.jsonl", "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")


def rec(key, title, abstract, origin="search"):
    return {"key": key, "origin": origin, "title": title, "abstract": abstract}


def answer(folder, rows):
    for md in sorted(folder.glob("*.md")):
        with open(md.with_suffix(".csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "decision", "reason"])
            ids = [line.split(":", 1)[1].strip() for line in md.read_text(encoding="utf-8").splitlines()
                   if line.startswith("id: ")]
            for i in ids:
                w.writerow(rows[i])


def test_title_only_record_batched(tmp_path):
    pool(tmp_path, [rec("pmid:1", "Pesticides in wells", ""), rec("pmid:2", "Lindane in tap water", "Some text.")])
    runner().main(["write"], root=tmp_path)
    text = "".join(p.read_text(encoding="utf-8") for p in (tmp_path / "data_raw/lit/screening/search/pass1").glob("*.md"))
    assert "Pesticides in wells" in text and text.count("id: T") == 2
    assert "CODES" in text                                    # the frozen prompt heads each batch
    ids = pd.read_csv(tmp_path / "data_raw/lit/screening/search/ids.csv", dtype=str)
    assert ids.set_index("id")["key"].to_dict() == {"T0001": "pmid:1", "T0002": "pmid:2"}


def test_only_search_origin_in_search_set(tmp_path):
    pool(tmp_path, [rec("pmid:1", "A", "x"), rec("report:cgwb", "Report", "", origin="report"),
                    rec("doi:10.1/c", "Chased", "y", origin="chase")])
    runner().main(["write"], root=tmp_path)
    ids = pd.read_csv(tmp_path / "data_raw/lit/screening/search/ids.csv", dtype=str)
    assert ids["key"].tolist() == ["pmid:1"]
    runner().main(["write", "--set", "chase"], root=tmp_path)
    ids = pd.read_csv(tmp_path / "data_raw/lit/screening/chase/ids.csv", dtype=str)
    assert ids["key"].tolist() == ["doi:10.1/c"] and ids["id"].tolist() == ["C0001"]


def _three(tmp_path):
    pool(tmp_path, [rec("pmid:1", "A", "x"), rec("pmid:2", "B", "y"), rec("pmid:3", "C", "z")])
    runner().main(["write"], root=tmp_path)
    base = tmp_path / "data_raw/lit/screening/search"
    return base


def test_collect_short_pass_raises(tmp_path):
    base = _three(tmp_path)
    answer(base / "pass1", {"T0001": ["T0001", "include", ""], "T0002": ["T0002", "exclude", "review"],
                            "T0003": ["T0003", "exclude", "not_india"]})
    answer(base / "pass2", {"T0001": ["T0001", "exclude", "not_india"], "T0002": ["T0002", "exclude", "review"],
                            "T0003": ["T0003", "exclude", "not_india"]})
    rows = list(csv.reader(open(next((base / "pass2").glob("*.csv")), encoding="utf-8")))
    with open(next((base / "pass2").glob("*.csv")), "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows(rows[:-1])                  # the reader stopped before the last record
    with pytest.raises(ValueError, match="1 records missing"):
        runner().main(["collect"], root=tmp_path)


def test_routes_and_agreement_written(tmp_path):
    base = _three(tmp_path)
    answer(base / "pass1", {"T0001": ["T0001", "include", ""], "T0002": ["T0002", "exclude", "review"],
                            "T0003": ["T0003", "exclude", "not_india"]})
    answer(base / "pass2", {"T0001": ["T0001", "exclude", "not_india"], "T0002": ["T0002", "exclude", "review"],
                            "T0003": ["T0003", "exclude", "not_india"]})
    runner().main(["collect"], root=tmp_path)
    routes = pd.read_csv(tmp_path / "data/lit/screening/ta_routes.csv", dtype=str, keep_default_na=False)
    assert routes.set_index("key")["route"].to_dict() == {"pmid:1": "full_text", "pmid:2": "chase", "pmid:3": "exclude"}
    assert set(routes["set"]) == {"search"}
    chase = pd.read_csv(tmp_path / "data/lit/screening/chase_sources.csv", dtype=str)
    assert chase["key"].tolist() == ["pmid:2"]
    agree = pd.read_csv(tmp_path / "outputs/lit/agreement.csv")
    row = agree.iloc[0]
    assert row["set"] == "search" and row["stage"] == "title_abstract" and row["n"] == 3
    assert row["percent"] == pytest.approx(66.667, abs=1e-3)


def test_only_resplits_one_batch(tmp_path):
    pool(tmp_path, [rec(f"pmid:{i}", "T" * 50, "a" * 500) for i in range(1, 7)])
    runner().main(["write", "--max-chars", "2000"], root=tmp_path)
    p1 = tmp_path / "data_raw/lit/screening/search/pass1"
    before = sorted(p.name for p in p1.glob("*.md"))
    runner().main(["write", "--pass", "1", "--only", before[0].removesuffix(".md")], root=tmp_path)
    after = sorted(p.name for p in p1.glob("*.md"))
    assert before[0] not in after and len(after) == len(before) + 1
    text = "".join(p.read_text(encoding="utf-8") for p in p1.glob("*.md"))
    assert text.count("id: T") == 6                         # every record still in exactly one batch
