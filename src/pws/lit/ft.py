"""Full-text replies: strict parsing, row checks and reconciliation of two readings on code-normalised keys (study 32
Phase 2, plan v0.2).

Two readers write the same row differently ("Orissa"/"Odisha", "tap water"/"tap", "γ-HCH"/"gamma-HCH", "0.2"/"0.20").
Rows are matched on keys the code normalises (`KEYS`) and values are compared after a numeric reading, so a spelling is
never a disagreement; a different number, a missing row or a different decision or reason code is.
"""
import csv
import io
import re

import pandas as pd

from pws.lit.analytes import _norm
from pws.lit.context import CANONICAL_UNITS
from pws.lit.eligibility import EXCLUSION_REASONS, normalise_water_type
from pws.lit.extract_schema import EXTRACTION_FIELDS
from pws.lit.review import reconcile
from pws.lit.rules import verify_fields

KEYS = ["study_id", "k_state", "k_water", "k_analyte"]
MULTIPLE = "multiple"   # results pooled across States and never separated (Task 2 ruling); States listed in `district`
COMPARE_FIELDS = [f for f in verify_fields() if f not in ("water_type", "analyte_reported")]   # the other two are keys
_ALIASES = {"orissa": "Odisha", "pondicherry": "Puducherry", "uttaranchal": "Uttarakhand", "new delhi": "Delhi",
            "nct of delhi": "Delhi", "nct delhi": "Delhi", "national capital territory of delhi": "Delhi",
            "chattisgarh": "Chhattisgarh", "jammu and kashmir": "Jammu & Kashmir", "j&k": "Jammu & Kashmir",
            "andaman and nicobar": "Andaman & Nicobar", "andaman and nicobar islands": "Andaman & Nicobar",
            "andaman & nicobar islands": "Andaman & Nicobar", "dadra and nagar haveli": "Dadra & Nagar Haveli & Daman & Diu",
            "daman and diu": "Dadra & Nagar Haveli & Daman & Diu",
            "dadra and nagar haveli and daman and diu": "Dadra & Nagar Haveli & Daman & Diu",
            "tamilnadu": "Tamil Nadu", "west bengal state": "West Bengal"}
_UNITS = {u.casefold(): u for u in CANONICAL_UNITS}


def state_of(label) -> str | None:
    """The canonical State or UT for a label, `multiple` for pooled results, None if unknown."""
    key = " ".join(str(label or "").replace("\u00a0", " ").split()).strip(" .").casefold()
    if key == MULTIPLE:
        return MULTIPLE
    return _UNITS.get(key) or _ALIASES.get(key)


def _states_in(label) -> list[str | None]:
    """Every State a cell names: the whole label first (Jammu and Kashmir), then its parts."""
    whole = state_of(label)
    if whole is not None:
        return [whole]
    parts = [p for p in re.split(r"\s*(?:;|,|&|\band\b|/)\s*", str(label or "")) if p.strip()]
    return [state_of(p) for p in parts] or [None]


def _refuse_split_block(rest: list[str], header: str, name: str) -> None:
    """A blank line ends a block only if what follows is not more of its rows: the next non-blank line with as many CSV
    cells as the header (final review I5) means the block was split, and silently keeping the first part loses rows."""
    width = len(next(csv.reader([header])))
    for line in rest:
        s = line.strip()
        if not s:
            continue
        if s.startswith("```") or s in ("DECISION", "ROWS", "NOTES", "VALUES", "SAME_SAMPLES"):
            return
        if width > 1 and len(next(csv.reader([s]))) == width:
            raise ValueError(f"block {name} is split by a blank line: rows follow it")
        return


def _block(text: str, name: str) -> list[list[str]] | None:
    """The CSV lines that follow a line reading exactly `name`, up to a blank line, a fence or the next block name."""
    lines = text.replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        if line.strip() == name:
            body = []
            for j, nxt in enumerate(lines[i + 1:], start=i + 1):
                s = nxt.strip()
                if s.startswith("```"):
                    if body:
                        break
                    continue
                if not s or s in ("DECISION", "ROWS", "NOTES", "VALUES", "SAME_SAMPLES"):
                    if body:
                        if not s:
                            _refuse_split_block(lines[j + 1:], body[0], name)
                        break
                    continue
                body.append(nxt)
            return list(csv.reader(io.StringIO("\n".join(body))))
    return None


def _code(reason) -> str:
    return re.split(r"[\s:;,(]+", str(reason or "").strip().lower(), maxsplit=1)[0]


def parse_reply(text: str) -> tuple[dict, pd.DataFrame]:
    """({key, decision, reason}, rows) from a reader's or adjudicator's reply; raises on anything malformed."""
    decision_block, rows_block = _block(text, "DECISION"), _block(text, "ROWS")
    if decision_block is None or rows_block is None:
        raise ValueError("the reply needs a DECISION block and a ROWS block")
    if len(decision_block) < 2 or [c.strip() for c in decision_block[0]] != ["key", "decision", "reason"]:
        raise ValueError("the DECISION block needs the header key,decision,reason and one line")
    cells = decision_block[1] + ["", "", ""]
    decision = {"key": cells[0].strip(), "decision": cells[1].strip().lower(), "reason": cells[2].strip()}
    if decision["decision"] not in ("include", "exclude"):
        raise ValueError(f"decision must be include or exclude, not {decision['decision']!r}")
    if decision["decision"] == "exclude" and _code(decision["reason"]) not in EXCLUSION_REASONS:
        raise ValueError(f"the reason {decision['reason']!r} does not start with one of the codes {EXCLUSION_REASONS}")
    if not rows_block or [c.strip() for c in rows_block[0]] != list(EXTRACTION_FIELDS):
        raise ValueError(f"the ROWS block's columns must be exactly {EXTRACTION_FIELDS}")
    body = [r for r in rows_block[1:] if any(c.strip() for c in r)]
    bad = [r for r in body if len(r) != len(EXTRACTION_FIELDS)]
    if bad:
        raise ValueError(f"{len(bad)} ROWS line(s) do not have {len(EXTRACTION_FIELDS)} cells, e.g. {bad[0][:4]}")
    rows = pd.DataFrame([[c.strip() for c in r] for r in body], columns=list(EXTRACTION_FIELDS), dtype=object)
    return decision, rows


def validate_rows(rows: pd.DataFrame) -> list[str]:
    """Problems that send a paper back to its reader: a cell naming several States or none known, a water type the code
    cannot map, a key repeated within the paper."""
    problems = []
    for i, r in rows.iterrows():
        states = _states_in(r["state"])
        if None in states:
            problems.append(f"row {i}: unknown State {r['state']!r}")
        elif len(set(states)) > 1:
            problems.append(f"row {i}: one State per row, not {r['state']!r}")
        try:
            normalise_water_type(r["water_type"])
        except ValueError:
            problems.append(f"row {i}: unknown water type {r['water_type']!r}")
    if not problems and not rows.empty:
        keyed = norm_keys(rows)
        dup = keyed[keyed.duplicated(KEYS, keep=False)]
        if not dup.empty:
            problems.append(f"a State x water type x analyte appears twice: {dup[KEYS].iloc[0].tolist()}")
    return problems


def include_problems(decision: dict, rows: pd.DataFrame) -> list[str]:
    return ["an included paper has no rows"] if decision["decision"] == "include" and rows.empty else []


def norm_keys(rows: pd.DataFrame) -> pd.DataFrame:
    out = rows.copy()
    out["k_state"] = [_states_in(s)[0] for s in out["state"]]
    out["k_water"] = [normalise_water_type(w) for w in out["water_type"]]
    out["k_analyte"] = [_norm(a) for a in out["analyte_reported"]]
    return out


def row_ids(rows: pd.DataFrame) -> pd.Series:
    return rows["study_id"].astype(str) + "|" + rows["k_state"] + "|" + rows["k_water"] + "|" + rows["k_analyte"]


def canon(value) -> str:
    """A cell as compared: numbers by value (0.2 = 0.20 = 0,2), everything else trimmed and lower-cased."""
    text = str(value if value is not None else "").strip()
    if text.lower() in ("", "nan", "none"):
        return ""
    number = text.replace(",", ".") if re.fullmatch(r"-?\d+,\d+", text) else text
    try:
        return repr(float(number))
    except ValueError:
        return text.lower()


def reconcile_paper(d1: dict, rows1: pd.DataFrame, d2: dict, rows2: pd.DataFrame) -> dict:
    """status agreed_include | agreed_exclude | adjudicate, the agreed reason, the agreed rows and the disagreements."""
    empty = pd.DataFrame(columns=KEYS)
    if d1["decision"] != d2["decision"]:
        return {"status": "adjudicate", "reason": "", "agreed_rows": empty, "disagreements": empty}
    if d1["decision"] == "exclude":
        same = _code(d1["reason"]) == _code(d2["reason"])
        return {"status": "agreed_exclude" if same else "adjudicate", "reason": _code(d1["reason"]) if same else "",
                "agreed_rows": empty, "disagreements": empty}
    k1, k2 = norm_keys(rows1), norm_keys(rows2)
    for frame in (k1, k2):
        for col in COMPARE_FIELDS:
            frame[col + "__c"] = [canon(v) for v in frame[col]]
    compare = [c + "__c" for c in COMPARE_FIELDS]
    agreed_keys, differ = reconcile(k1, k2, KEYS, compare)
    agreed = k1.merge(agreed_keys[KEYS], on=KEYS)[list(rows1.columns) + KEYS[1:]]
    return {"status": "agreed_include" if differ.empty else "adjudicate", "reason": "",
            "agreed_rows": agreed.reset_index(drop=True), "disagreements": differ}
