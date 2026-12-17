# Deviations from the analysis plan

## DEV-1 (12 December 2026): changes from the independent pre-freeze review

Results seen: no (no register-wide count of gaps, no consumption share by state and no Table 1 or 2 had been computed; the review checked transcriptions and rules). Changes made after the
plan's first commit and before registration:
- `data/who_entry_map.csv`: WHO's 1,2-dibromoethane entry now maps to the register's ethylene dibromide (it had been left unmapped); two unmapped entries (1,2-dichloropropane, methamidophos) have a corrected reason.
- Consumption and coverage now share one family helper (`family_of`, including the curated assess-via alias), so a consumption row such as "Alphamethrin" is counted under the same family as coverage assigns.
- The family limit shown for IS 10500 is the lowest named limit in the family (hch: 0.01 ug/L).
- Table 3 columns: WHO guideline values and WHO health-based values are separate columns and the ratio to WHO uses the guideline value only.
- Plan wording: the lower bound counts rows that name a single active; Table 1 counts 346 actives and 341 coverage families; Table 2's terms are defined; the WHO `not_covered` state is limited to the pesticide Tables 8.12 to 8.19;
  "what had been seen" corrected (the Annex D list is not identical to Table 5; the rule tests' computations are disclosed); page conventions and the mineral-water list wording recorded.
- Tests added for each of these and for the data files (entry map, expansions, assess-via, printed values, footer text); README and CITATION corrected to the plan's title, a single author and version 0.1.0.

## DEV-2 (12 December 2026): wording and presentation changes after the first draft and its accuracy review

Results seen: yes. (1) Table 3's note (and the manuscript) no longer says that IS 10500 "followed" WHO's third edition; its foreword lists WHO's 2008 guidelines among several references, so
differences from the current WHO values "may reflect WHO's revisions or other sources". (2) In the manuscript the table of the 18 named rows is Table 2 and the gap list is Table 3, and the limits figure
is Fig. 1 and the consumption figure Fig. 2 (the order of citation in the text); the plan's numbering is otherwise unchanged. The 18-row table carries the two ratios (IS 14543 to IS 10500; IS 10500 to the WHO
guideline value). (3) Interpretive wording: "older pesticides" is dropped (half of the 18 rows are banned; no dates were used); limitations are stated in the abstract.

## DEV-3 (18 December 2026): extension with measured water data (plan v0.2)

Results seen: v1 results yes (published); no measured-water record retrieved. The Journal of Consumer Protection and Food Safety
desk-rejected the v1 census ("subject's specificity", received by 17 December 2026). On 18 December 2026 the author chose
Exposure and Health and asked for the paper to be strengthened. Plan v0.2 (`docs/ANALYSIS_PLAN_v0.2.md`) therefore reverses two v1
non-goals for a new layer only: it adds published measurements (water data) and population context, and the new layer may use the
word "exposure" in its framing (never an intake, dose or risk estimate). The v1 rule "no water-quality data" and v1's wording rule
still govern questions 1 to 4; v1 outputs are unchanged and are read, not recomputed. Approaches considered and the author's
decisions are in the design document (approved 18 December 2026).
