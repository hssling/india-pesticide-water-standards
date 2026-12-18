"""Two-pass review helpers: the title-and-abstract route, agreement and reconciliation (ported from study 27; study 32
routing, Phase 2). The author check is drawn by `pws.lit.check.draw_sample`; this module has no sampling rule."""
import re

import pandas as pd


def _code(reason) -> str:
    """The code a reader wrote: the first word of the reason, lower case."""
    return re.split(r"[\s:;,(]+", str(reason or "").strip().lower(), maxsplit=1)[0]


def ta_route(pass1, pass2, reason1, reason2):
    """Where a title-and-abstract record goes: "full_text", "chase" or "exclude".

    Either reader includes it: full text (DEV-4: a disagreement is read again by both readers at full text and settled
    there by the adjudicator, so nothing a reader kept is dropped). Both exclude it and either reason's code is `review`:
    "chase", so the review's references are chased one level (DEV-6) although the review itself is never included.
    Otherwise it is excluded."""
    decisions = (str(pass1).strip().lower(), str(pass2).strip().lower())
    if "include" in decisions:
        return "full_text"
    if "review" in (_code(reason1), _code(reason2)):
        return "chase"
    return "exclude"


def agreement(pass1, pass2):
    """Agreement between two reader passes on the two-category decision, id -> "include" | "exclude" for each (ported
    verbatim from study 27 commit 5e8a479).

    Returns {"n", "percent", "kappa"}: n records, percent agreement (0 to 100) and Cohen's kappa. Kappa is NaN, not 1,
    when chance agreement is itself 1 (both passes used one category for every record): it has no value there and the
    paper must say so rather than quote a number. Raises ValueError if the two passes do not cover the same records, if
    there are none, or if a decision is not include or exclude."""
    if set(pass1) != set(pass2):
        raise ValueError(f"the two passes cover different records: {len(set(pass1) ^ set(pass2))} ids are in only one")
    if not pass1:
        raise ValueError("no records to compare")
    clean = lambda value: str(value).strip().lower()  # noqa: E731
    pairs = [(clean(pass1[key]), clean(pass2[key])) for key in pass1]
    for decision in {d for pair in pairs for d in pair}:
        if decision not in ("include", "exclude"):
            raise ValueError(f"a decision must be include or exclude, not {decision!r}")
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    chance = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in ("include", "exclude"))
    kappa = float("nan") if chance == 1 else (observed - chance) / (1 - chance)
    return {"n": n, "percent": 100 * observed, "kappa": kappa}


def reconcile(pass1, pass2, keys, fields):
    """Rows where both passes give the same value in every field, and all other rows with both versions."""
    for frame in (pass1, pass2):
        if frame.duplicated(keys).any():
            raise ValueError("a key appears twice in one pass; add the field that tells the rows apart to the keys")
    both = pass1[keys + fields].merge(pass2[keys + fields], on=keys, how="outer", suffixes=("", "_2"))
    both = both.fillna("")
    clean = lambda s: s.astype(str).str.strip().str.lower()  # noqa: E731
    same = pd.Series(True, index=both.index)
    for name in fields:
        same &= clean(both[name]).eq(clean(both[name + "_2"]))
    return both.loc[same, keys + fields].reset_index(drop=True), both.loc[~same].reset_index(drop=True)
