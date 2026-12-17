"""Eligibility, water types and era for the measured-concentration layer (study 32 extension, plan v0.2).

Reasons are checked in the registered order and the first that applies is the one recorded."""
EXCLUSION_REASONS = ("not_india", "no_water_matrix", "no_field_samples", "modelling_only", "review",
                     "no_pesticide_measured", "no_quantitative_result", "no_sampling_year_or_place", "before_2000",
                     "not_english", "duplicate_population", "full_text_not_retrieved")
# free-text water descriptions mapped to the six registered types (case and spacing ignored)
_WATER_MAP = {"tap": "tap", "tap water": "tap", "piped": "tap", "piped water": "tap", "municipal": "tap",
              "municipal supply": "tap", "treated water": "tap",
              "handpump_borewell": "handpump_borewell", "hand pump": "handpump_borewell", "handpump": "handpump_borewell",
              "borewell": "handpump_borewell", "bore well": "handpump_borewell", "tube well": "handpump_borewell",
              "tubewell": "handpump_borewell", "borehole": "handpump_borewell",
              "dug_well": "dug_well", "dug well": "dug_well", "open well": "dug_well", "well": "dug_well",
              "packaged": "packaged", "packaged drinking water": "packaged", "bottled": "packaged",
              "bottled water": "packaged", "mineral water": "packaged",
              "groundwater_other": "groundwater_other", "groundwater": "groundwater_other", "ground water": "groundwater_other",
              "spring": "groundwater_other", "surface": "surface", "surface water": "surface", "river": "surface",
              "lake": "surface", "reservoir": "surface", "canal": "surface", "pond": "surface", "dam": "surface"}
WATER_TYPES = ("tap", "handpump_borewell", "dug_well", "packaged", "groundwater_other", "surface")
SOURCE_WATER = frozenset({"groundwater_other", "surface"})
WATER_MATRICES = frozenset({"drinking", "tap", "handpump", "borewell", "tube well", "dug well", "well", "packaged",
                            "bottled", "groundwater", "surface", "river", "lake", "reservoir", "canal", "pond"})
FIRST_YEAR = 2000


def normalise_water_type(text) -> str:
    key = " ".join(str(text).replace("_", " ").casefold().split())
    key = key[:-6].strip() if key.endswith(" water") and key not in _WATER_MAP else key
    if key in _WATER_MAP:
        return _WATER_MAP[key]
    if key.replace(" ", "_") in WATER_TYPES:
        return key.replace(" ", "_")
    raise ValueError(f"unknown water type {text!r}")


def is_source_water(water_type: str) -> bool:
    return normalise_water_type(water_type) in SOURCE_WATER


def first_year(text) -> int | None:
    """The first four-digit year in a cell ('2010', '2010.0', '2008-2010'), or None."""
    import re
    m = re.search(r"(19|20)\d{2}", str(text))
    return int(m[0]) if m else None


def era(sampling_start) -> str:
    year = first_year(sampling_start)
    if year is None:
        raise ValueError(f"no sampling year in {sampling_start!r}")
    if year < FIRST_YEAR:
        raise ValueError(f"sampling year {year} is before {FIRST_YEAR}; such studies are listed, not analysed")
    return "2000-2014" if year <= 2014 else "2015-"


def exclusion_reason(record: dict) -> str | None:
    """`record` keys: india, matrices (list), field_samples, modelling_only, review, pesticide_measured, quantitative,
    sampling_start (int or None), language (ISO 639-1), duplicate_of ('' when none); optional has_year_and_place
    and full_text_retrieved (default True)."""
    start = record.get("sampling_start")
    checks = (
        ("not_india", not record["india"]),
        ("no_water_matrix", not any(str(m).casefold() in WATER_MATRICES for m in record["matrices"])),
        ("no_field_samples", not record["field_samples"]),
        ("modelling_only", record["modelling_only"]),
        ("review", record["review"]),
        ("no_pesticide_measured", not record["pesticide_measured"]),
        ("no_quantitative_result", not record["quantitative"]),
        ("no_sampling_year_or_place", not record.get("has_year_and_place", True)),
        ("before_2000", start is not None and int(start) < FIRST_YEAR),
        ("not_english", str(record["language"]).casefold() not in ("en", "eng", "english")),
        ("duplicate_population", bool(record.get("duplicate_of"))),
        ("full_text_not_retrieved", not record.get("full_text_retrieved", True)),
    )
    return next((reason for reason, hit in checks if hit), None)
