"""Pinned screening, verification and author-check rules (study 32 extension, plan v0.2).

Two readers screen every record (title/abstract and full text): the primary and an independent second reader; a fresh
adjudicator sees both readings; anything still unresolved goes to the author. Every value field of every extraction row is
re-read by a separate verifier pass. The author then checks a seeded sample stratified by water type plus a sample of
full-text exclusions; an error rate strictly above 5% overall, or in any field with at least 20 applicable rows, sends the
affected step back for a redo. If the registered searches return more than STOP_RULE_RECORDS records combined (before
de-duplication), screening does not start until the author has seen the count.
"""
MODELS = {"primary": "claude-sonnet-5-5", "second": "claude-haiku-5-5", "adjudicator": "claude-sonnet-5-5",
          "verifier": "claude-sonnet-5-5"}
AUTHOR_CHECK = {"n_included": 60, "n_excluded": 20, "seed": 32, "threshold": 0.05, "min_per_field": 20,
                "strata": "water_type"}
STOP_RULE_RECORDS = 1000
_VERIFY = ("sampling_start", "sampling_end", "water_type", "n_samples", "analyte_reported", "lod_value", "lod_unit",
           "detected", "detection_frequency", "central_value", "central_type", "max_value", "value_unit",
           "per_sample_counts_above_0_1")


def verify_fields() -> tuple[str, ...]:
    return _VERIFY


def stop_rule(counts: dict[str, int], acknowledged: int | None) -> bool:
    """True when screening must not start: the registered searches return more than STOP_RULE_RECORDS records combined
    (before de-duplication) and the author has not acknowledged that exact total."""
    total = sum(int(v) for v in counts.values())
    return total > STOP_RULE_RECORDS and acknowledged != total
