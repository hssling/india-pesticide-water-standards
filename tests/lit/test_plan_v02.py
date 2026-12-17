from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = (ROOT / "docs" / "ANALYSIS_PLAN_v0.2.md").read_text(encoding="utf-8")
DEV = (ROOT / "docs" / "DEVIATIONS.md").read_text(encoding="utf-8")


def _section(title):
    return PLAN.split(f"## {title}")[1].split("\n## ")[0]


def test_plan_names_questions_rules_and_outputs():
    for q in ("Question 5", "Question 6", "Question 7", "Question 8"):
        assert q in PLAN, q
    for item in ("not_india", "no_water_matrix", "no_field_samples", "modelling_only", "review", "no_pesticide_measured",
                 "no_quantitative_result", "before_2000", "not_english", "duplicate_population",
                 "not_tested", "not_detected", "not_detected_lod_high", "detected", "above", "not_above", "cannot_judge",
                 "exact", "component", "sum", "IS 10500 named limit", "0.1 ug/L", "packaged-water/EU benchmark",
                 "never a legal limit for tap water", "WHO guideline value", "named_is10500", "who_only", "neither",
                 "not_registered", "not_classified", "2000-2014", "2015 onward", "untreated source water, for orientation",
                 "tap", "handpump_borewell", "dug_well", "packaged", "groundwater_other", "surface",
                 "claude-sonnet-5-5", "claude-haiku-5-5", "1,000", "60", "20", "seed 32", "5%",
                 "WS_SRCE_P_TUB", "WS_WTRT_P_NTR", "composite", "36", "Tech. Grade/Formulation", "ranks only",
                 "Table 1", "Table 2", "Table 3", "Fig. 1", "Fig. 2", "PRISMA", "supplement", "study x pesticide x water type"):
        assert item in PLAN, item


def test_plan_states_the_queries_and_counts():
    q = _section("Searches")
    for item in ("measured_water.yaml", "PubMed", "Europe PMC", "148", "340", "488", "18 December 2026", "438f90fda4ecafef",
                 "3d4ec1a76bf81fe6", "CGWB", "CPCB", "no OCR", "reference chasing"):
        assert item in q, item


def test_plan_discloses_what_had_been_seen():
    seen = _section("What had been seen before registration")
    for item in ("346", "11", "18.4", "66.6", "21409364", "18472552", "37581825", "42430166", "Centre for Science and Environment",
                 "148", "340", "NFHS-5", "DPPQS", "no record was retrieved"):
        assert item in seen, item


def test_dev3_records_the_reversal_of_v1_non_goals():
    dev3 = DEV.split("## DEV-3")[1]
    for item in ("18 December 2026", "water data", "exposure", "Exposure and Health", "desk", "author", "v1 outputs are unchanged"):
        assert item in dev3, item
