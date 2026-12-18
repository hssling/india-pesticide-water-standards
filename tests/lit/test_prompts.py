"""Phase 2 Task 2: the frozen reader prompts list exactly the codes and columns the code enforces."""
import re
from pathlib import Path

import pytest

from pws.lit import rules
from pws.lit.eligibility import EXCLUSION_REASONS
from pws.lit.extract_schema import EXTRACTION_FIELDS
from pws.lit.screen import TA_REASONS

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "docs" / "prompts"


def block(name: str, header: str) -> tuple[str, ...]:
    """The lines of the fenced block that follows a line reading exactly `header` (CODES or COLUMNS)."""
    text = (PROMPTS / name).read_text(encoding="utf-8")
    m = re.search(rf"^{header}\s*\n```[a-z]*\n(.*?)\n```", text, re.M | re.S)
    if m is None:
        raise AssertionError(f"{name} has no {header} block")
    return tuple(line.strip() for line in m.group(1).splitlines() if line.strip())


def test_ta_codes_match():
    assert block("ta_screen.md", "CODES") == TA_REASONS


def test_ft_codes_match():
    assert block("ft_extract.md", "CODES") == EXCLUSION_REASONS


def test_ft_columns_match():
    assert block("ft_extract.md", "COLUMNS") == EXTRACTION_FIELDS


def test_adjudicate_lists_the_same_codes_and_columns():
    assert block("adjudicate.md", "CODES") == EXCLUSION_REASONS
    assert block("adjudicate.md", "COLUMNS") == EXTRACTION_FIELDS


def test_verify_columns_match():
    assert block("verify.md", "COLUMNS") == rules.verify_fields()


@pytest.mark.parametrize("phrase", ["never a mean or median", "0.1 ug/L", "one State per row", "LOQ",
                                    "detected or not", "percent"])
def test_prompts_state_rules(phrase):
    assert phrase.lower() in (PROMPTS / "ft_extract.md").read_text(encoding="utf-8").lower()


def test_verify_says_nr():
    assert "NR" in (PROMPTS / "verify.md").read_text(encoding="utf-8")


def test_deviations_logged():
    text = (ROOT / "docs" / "DEVIATIONS.md").read_text(encoding="utf-8")
    for n in (4, 5, 6, 7):
        m = re.search(rf"^## DEV-{n} \(.*?\)(.*?)(?=^## DEV-|\Z)", text, re.M | re.S)
        assert m is not None, f"DEV-{n} missing"
        assert "Results seen: no" in m.group(1), f"DEV-{n} lacks 'Results seen: no'"
