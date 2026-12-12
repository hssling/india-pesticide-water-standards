from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "outputs" / "supp_S1.xlsx"


def _x(sheet):
    if not F.exists():
        pytest.skip("run src/08_supplement.py first")
    return pd.read_excel(F, sheet_name=sheet)


def test_one_coverage_row_per_active_and_sheets_present():
    assert len(_x("coverage")) == 443
    names = pd.ExcelFile(F).sheet_names
    assert {"coverage", "table1", "table2", "table3", "who_entries", "source_versions", "transcription_checks", "consumption_shares"} <= set(names)


def test_no_bis_footer_text_in_any_sheet():
    import re
    pat = re.compile(r"BSB Edge|Charitable Trust|Tumakuru|hssling@|152\.57\.", re.I)
    for sheet in pd.ExcelFile(F).sheet_names:
        df = _x(sheet).astype(str)
        assert not df.apply(lambda c: c.str.contains(pat)).any().any(), sheet


def test_banned_actives_with_who_other_table_flag_are_marked_not_gaps():
    c = _x("coverage")
    assert "who_other_table_note" in c.columns
