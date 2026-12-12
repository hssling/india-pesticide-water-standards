from pathlib import Path

PLAN = (Path(__file__).resolve().parents[1] / "docs" / "ANALYSIS_PLAN.md").read_text(encoding="utf-8")


def test_plan_names_every_output_state_and_rule():
    for item in ("Table 1", "Table 2", "Table 3", "Fig. 1", "Fig. 2", "Supplementary Table S1"):
        assert item in PLAN, item
    for rule in ("named_limit", "not_covered", "generic_by_wording", "guideline_value", "health_based_value_only", "no_value_established",
                 "excluded", "not_classified", "strongest state", "parent and metabolite rule", "parent_for_mrl", "IS 10500 is the headline",
                 "lower bound", "upper bound", "unregistered", "unidentified", "2021-22 to 2024-25", "provisional", "product tonnage",
                 "not in the census", "never \"unsafe\"", "routine monitoring of pesticides is generally not considered necessary",
                 "Annex D", "oxygen analogues", "18 rows", "17 actives", "341 coverage families", "mixture row is in no lower bound",
                 "Tables 8.10 and 8.11", "upper-bound product tonnage", "not active-ingredient tonnage"):
        assert rule in PLAN, rule


def test_plan_pins_source_versions_and_the_bis_handling():
    for v in ("printed page 4", "below detectable limits", "IS 10500:2012", "reaffirmed 2023", "Amendments 1 to 4", "IS 14543:2024", "Version 2", "4 November 2024", "17 December 2025",
              "fourth edition", "third addenda", "v1.0.2", "v1.0.0", "never committed", "account details"):
        assert v in PLAN, v


def test_plan_discloses_what_had_been_seen():
    seen = PLAN.split("## What had been seen before registration")[1].split("\n## ")[0]
    for value in ("18", "Tables 8.12", "8.19", "study 30", "feasibility", "18 to 19%", "rule tests", "atrazine", "IS 14543", "80 WHO entries", "8 of the 18 rows",
                  "no consumption shares by state"):
        assert value in seen, value


def test_plan_states_the_two_readings_of_the_packaged_water_limit():
    assert "BIS text" in PLAN and "FSSAI" in PLAN and "mark stopped being mandatory" in PLAN and "17 October 2024" in PLAN
