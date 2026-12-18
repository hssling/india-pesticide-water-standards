"""A study found eligible after verification joins the rows only when two readings agree (DEV-11)."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from pws.lit.extract_schema import EXTRACTION_FIELDS

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("late", ROOT / "src" / "26_late_study.py")
late = importlib.util.module_from_spec(spec)
spec.loader.exec_module(late)


def _rows(**over):
    row = dict.fromkeys(EXTRACTION_FIELDS, "") | {
        "study_id": "k", "state": "Bihar", "sampling_start": "2019", "sampling_end": "2019", "water_type": "surface",
        "analyte_reported": "Diuron", "detected": "yes", "max_value": "0.047", "value_unit": "ug/L"} | over
    return pd.DataFrame([row])[list(EXTRACTION_FIELDS)]


INC, EXC = {"decision": "include", "reason": ""}, {"decision": "exclude", "reason": "review"}


def test_a_unit_spelling_is_not_a_difference_but_a_value_is():
    assert len(late.agreed(INC, _rows(), INC, _rows(value_unit="µg.L-1"))) == 1
    with pytest.raises(ValueError, match="max_value"):
        late.agreed(INC, _rows(), INC, _rows(max_value="0.47"))
    with pytest.raises(ValueError, match="only one reading"):
        late.agreed(INC, _rows(), INC, _rows(analyte_reported="Atrazine"))
    with pytest.raises(ValueError, match="include"):
        late.agreed(INC, _rows(), EXC, _rows())


def test_a_study_already_in_the_rows_is_refused():
    rows = pd.DataFrame({"key": ["k"], "row_id": ["k|x"]})
    with pytest.raises(ValueError, match="already"):
        late.add(rows, pd.DataFrame({"key": ["k"]}), "k", _rows(), "note")
