"""Eligibility, water types and era for the measured-concentration layer (study 32 extension, plan v0.2).

Reasons are checked in the registered order and the first that applies is the one recorded."""
EXCLUSION_REASONS = ("not_india", "no_water_matrix", "no_field_samples", "modelling_only", "review",
                     "no_pesticide_measured", "no_quantitative_result", "before_2000", "not_english",
                     "duplicate_population")
WATER_TYPES = ("tap", "handpump_borewell", "dug_well", "packaged", "groundwater_other", "surface")
SOURCE_WATER = frozenset({"groundwater_other", "surface"})
WATER_MATRICES = frozenset({"drinking", "tap", "handpump", "borewell", "tube well", "dug well", "well", "packaged",
                            "bottled", "groundwater", "surface", "river", "lake", "reservoir", "canal", "pond"})
FIRST_YEAR = 2000


def is_source_water(water_type: str) -> bool:
    if water_type not in WATER_TYPES:
        raise ValueError(f"unknown water type {water_type!r}")
    return water_type in SOURCE_WATER


def era(sampling_start: int) -> str:
    year = int(sampling_start)
    if year < FIRST_YEAR:
        raise ValueError(f"sampling year {year} is before {FIRST_YEAR}; such studies are listed, not analysed")
    return "2000-2014" if year <= 2014 else "2015-"


def exclusion_reason(record: dict) -> str | None:
    """`record` keys: india, matrices (list), field_samples, modelling_only, review, pesticide_measured, quantitative,
    sampling_start (int or None), language (ISO 639-1), duplicate_of ('' when none)."""
    start = record.get("sampling_start")
    checks = (
        ("not_india", not record["india"]),
        ("no_water_matrix", not any(str(m).casefold() in WATER_MATRICES for m in record["matrices"])),
        ("no_field_samples", not record["field_samples"]),
        ("modelling_only", record["modelling_only"]),
        ("review", record["review"]),
        ("no_pesticide_measured", not record["pesticide_measured"]),
        ("no_quantitative_result", not record["quantitative"]),
        ("before_2000", start is not None and int(start) < FIRST_YEAR),
        ("not_english", str(record["language"]).casefold() not in ("en", "eng", "english")),
        ("duplicate_population", bool(record.get("duplicate_of"))),
    )
    return next((reason for reason, hit in checks if hit), None)
