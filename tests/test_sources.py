import csv
import subprocess
from pathlib import Path

import pytest

from pws.sources import sha256_file

ROOT = Path(__file__).resolve().parents[1]
ROWS = list(csv.DictReader(open(ROOT / "data" / "source_register.csv", encoding="utf-8")))


def _manifest(folder):
    return list(csv.DictReader(open(ROOT / "data" / folder / "MANIFEST.csv", encoding="utf-8")))


def test_copies_match_manifest():
    s24, s30 = _manifest("study24"), _manifest("study30")
    assert {r["file"] for r in s24} == {"registered_pesticides.csv", "banned_pesticides.csv", "pesticide_synonyms.csv",
                                         "census_pairs.csv"}
    assert {r["file"] for r in s30} == {"classification.csv", "universe.csv"}
    assert {r["tag"] for r in s24} == {"v1.0.2"} and {r["tag"] for r in s30} == {"v1.0.0"}
    for folder, rows in (("study24", s24), ("study30", s30)):
        assert all(sha256_file(ROOT / "data" / folder / r["file"]) == r["sha256"] for r in rows)


def test_every_register_row_has_hash_and_date_or_is_unavailable():
    assert len({r["source_id"] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        assert r["url"].startswith("https://"), r["source_id"]
        assert len(r["accessed"]) == 10, r["source_id"]
        if r["status"] == "archived":
            assert len(r["sha256"]) == 64, r["source_id"]
        else:
            assert r["status"] == "unavailable" and r["note"], r["source_id"]


def test_required_sources_registered_and_bis_rows_carry_the_warning():
    ids = {r["source_id"]: r for r in ROWS}
    assert {"is10500_2012", "is14543_2024", "fssai_ch210", "fssai_scheme_2025", "who_gdwq4_3add_chemical",
            "who_gdwq4_3add_annex3", "who_gdwq4_3add_full", "dppqs_use"} <= set(ids)
    for k in ("is10500_2012", "is14543_2024"):
        assert "never redistribute" in ids[k]["note"]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["source_id"])
def test_registered_files_match_their_hash_when_present(row):
    path = ROOT / row["file"]
    if row["status"] != "archived" or not path.exists():
        pytest.skip("not archived or the source is not on this machine")
    assert sha256_file(path) == row["sha256"]


def test_no_pdf_is_tracked_by_git():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.splitlines()
    assert not [f for f in out if f.lower().endswith(".pdf")]
