# Study 32 Analysis Plan v0.2: measured pesticide concentrations in Indian water against the named limits

**Version:** 0.2, an extension of the registered plan v0.1.0 (doi 10.5281/zenodo.25130030), frozen before any search record is
retrieved, screened or extracted. Released as code v1.1.0 on the same Zenodo concept (10.5281/zenodo.25130029).
**Author:** Siddalingaiah H S, ORCID 0000-0002-4771-8285 (single author).
**Design:** `nexus_studies/docs/superpowers/specs/2026-12-18-study32-measured-water-layer-design.md` (approved 18 December 2026).
**Unchanged:** v1 questions 1 to 4, their rules, code, data and outputs (`docs/ANALYSIS_PLAN.md`, code v1.0.0). The census is read
from v1 `outputs/coverage.csv` and `outputs/family_tonnage_2024_25.csv` without change.

## Questions

- **Question 5.** Which pesticides have been measured in Indian drinking water and its sources (published studies with sampling from
  2000 onward), and which did each study detect?
- **Question 6.** For each measured pesticide: its census state and v1 status, and how many study x State x pesticide x water type
  rows are above, not above, or cannot be judged against each benchmark.
- **Question 7.** Do studies test the named (largely banned) list rather than the high-tonnage registered actives? The top registered
  actives by 2024-25 tonnage are set against the number of studies that tested them, by sampling era.
- **Question 8.** Population context, descriptive only: State ranks for reliance on groundwater as the main drinking-water source,
  untreated drinking water, and reported chemical pesticide use, beside the number of measuring studies per State.

## Eligibility

Included: a primary measurement of at least one pesticide active ingredient in drinking water (tap, hand pump or borewell, dug well,
packaged) or a drinking-water source (groundwater, river, lake, reservoir, canal) in India, with place and sampling year stated and
concentrations or detection frequencies reported. Exclusion reasons, applied in this order, the first that applies recorded:
`not_india`, `no_water_matrix` (soil, sediment, food or biota only), `no_field_samples` (method development only),
`modelling_only`, `review` (used for reference chasing only), `no_pesticide_measured`, `no_quantitative_result`,
`no_sampling_year_or_place`, `before_2000` (all sampling before 2000; listed in the supplement, not analysed), `not_english`,
`duplicate_population` (the same samples in several papers: the paper with the most analytes x samples is kept, then the
earliest published), `full_text_not_retrieved` (no open full text; shown as "reports not retrieved" in the PRISMA flow). No language filter is applied
in the search; non-English records are excluded at screening and counted in the PRISMA flow. English-language peer-reviewed papers
and official government reports only.

## Searches

The registered strings are built from `data/search/measured_water.yaml` by `pws.lit.queries.build_queries`: PubMed and Europe PMC,
each requiring a water term AND an India term (India, Indian, every State and UT, MeSH India; no affiliation field) AND a pesticide
term (generic classes and their abbreviations OCP/OPP, BHC, MeSH Pesticides, every IS 10500 named active and commonly measured
actives) AND a measurement term (residue*, concentration*, detect*,
monitor*, contamina*, occurrence), published 2000 onward. Count-only probe on 18 December 2026 (`src/11_count_probe.py`; no record
retrieved): first strings PubMed 148 (string hash 438f90fda4ecafef), Europe PMC 340 (3d4ec1a76bf81fe6), 488 combined; registered
strings after adding the remaining IS 10500 actives and class abbreviations PubMed 149 (241c7000d48eec6f), Europe PMC 342
(900a6b7f04739918), 491 combined before de-duplication.
Hand search: Central Ground Water Board (CGWB) and Central Pollution Control Board (CPCB) reports, digital PDFs that report
pesticide results only, no OCR of scanned reports. One level of reference chasing (backward) from every included study and every
review found; chased records go through both readers. **Stop rule:** if the registered searches return more than 1,000 records
combined when run, screening does not start until the author has seen the count; strings are never narrowed silently.

## Screening, extraction and verification

Two readers on every record at title/abstract and at full text: primary `claude-sonnet-5-5`, independent second reader
`claude-haiku-5-5`; a fresh `claude-sonnet-5-5` adjudicator sees both readings; anything unresolved goes to the author. Full text
from open sources only. The extraction unit is the study x State x pesticide x water type row (a multi-State study gives one row per
State, with that State's samples where reported), one row for every analyte tested, detected or not; the verifier checks that a
study's rows match its stated `analytes_tested` count (`pws.lit.summarise.panel_incomplete`). Fields:
`pws.lit.extract_schema.EXTRACTION_FIELDS`. `max_value` is the reported maximum or, where only a range is given, its upper end; a
mean or median is never used as the maximum, so a study reporting only central values or only detection frequencies gives
`cannot_judge`. `detection_frequency` is a percentage (0-100). `per_sample_counts_above_0_1` is filled only where the study
reports per-sample values and its LOD is at or below 0.1 ug/L. "ND" means below the stated LOD; where only an LOQ is given, the LOQ
is the threshold; "<x" is a non-detect at x. Water types: `tap`, `handpump_borewell`, `dug_well`,
`packaged`, `groundwater_other`, `surface`. A short appraisal (sampling described, LOD stated, QA/QC or recovery reported, units
unambiguous) is reported, not used to exclude. Every value field is re-read by a separate `claude-sonnet-5-5` verifier pass.

**Author check:** 60 included extraction rows stratified by water type plus 20 full-text exclusions, seed 32
(`pws.lit.check.draw_sample`, `draw_excluded`); an error rate strictly above 5% overall, or in any field with at least 20
applicable rows, sends the affected step back for a redo.

## Analytes, census states and benchmarks

Measured names resolve through `data/lit/analyte_aliases.csv` (isomers, metabolites and sums, each with a reason), then v1's
resolver, then a census key itself; a name no source knows is unmatched, never guessed. Class totals ("Total OCPs") are their own
kind, `class_total`, and match no single active. Unmatched and class-total rows, and rows whose cells could not be read (an
`issue` note: unit refused, value unparsed, detected "no" with a value, water type or sampling year missing), are kept, flagged
`cannot_judge` and counted in the supplement. gamma-HCH is lindane; HCH reported without an isomer is a sum with no
IS 10500 row; a metabolite counts under an IS 10500 row only where the row's own definition includes it (DDE and DDD under DDT;
endosulfan sulphate under endosulfan). Census states (v1, unchanged): `named_is10500`, `who_only` (WHO assessed in any form),
`neither`, `not_registered` (no member of the family is registered: banned, refused, withdrawn), `not_classified`
(biologicals) and `not_in_census` (a measured active v1 never listed, for example methoxychlor). States are family-level (an active
with its salts, esters and folded isomers: glyphosate with its salts, paraquat, 2,4-D, cypermethrin), and every row also carries
the family's v1 status (registered before restricted before banned).

Benchmarks: the **IS 10500 named limit** (where one exists); **0.1 ug/L** per pesticide, labelled the "packaged-water/EU benchmark"
and never a legal limit for tap water; the **WHO guideline value** (Tables 8.14 and 8.19 only). Units are converted to ug/L
(ng/L, mg/L, ppt, ppb, ppm read as mass per volume); a solid-matrix unit is refused, never converted.

Detection states, never merged: `not_tested`, `not_detected` (LOD at or below the benchmark), `not_detected_lod_high` (LOD above
the benchmark or not stated), `detected`, `detection_unknown` (the study does not say; a reported value counts as detected). Flags per row and benchmark: `above`, `not_above`, `cannot_judge`; equal to the limit is
not above. How a measured analyte relates to a limit decides what it can show: `exact` (the analyte is what the limit is defined
for), `component` (part of a summed limit: can show above, never not above), `sum` (a sum against a per-pesticide limit: can show
not above, never above), none (cannot judge). Rows for surface and other groundwater are labelled
"untreated source water, for orientation" and never described as a breach. A bare parent name for a summed limit (bare "DDT" against the DDT row or WHO's DDT
value) is treated as a component (it can show "above", never "not above"); a metabolite (p,p'-DDE, heptachlor epoxide) counts as
its own pesticide against the 0.1 ug/L benchmark, as in the EU's definition of relevant metabolites. No pooled national concentration and no meta-analysis: studies are summarised by
pesticide and water type with ranges; mean and median central values are never averaged together.

## Population context

NFHS-5 (2019-21) State/UT indicators from the DHS Program API (IA2020DHS, subnational), all with the de jure population as
denominator: groundwater as main drinking-water source = WS_SRCE_P_TUB + WS_SRCE_P_PWL + WS_SRCE_P_UWL; surface water
WS_SRCE_P_SRF; piped into dwelling WS_SRCE_P_PIP; not treating water WS_WTRT_P_NTR. The API's five composite units (for example
"Jammu, Kashmir & Ladakh") are dropped, leaving 36 units. DPPQS State-wise consumption of chemical pesticides (2021-22 to 2025-26;
2024-25 used, 2025-26 provisional and apart) is reported in "M.T. (Tech. Grade/Formulation)", a mixed basis, so it is used as
ranks only; "NR" and "Organic State" (Sikkim) are notes, not zeros; an outlying State value is reported as such. The display is
side by side; no correlation, threshold or ecological inference is computed.

## Outputs

Table 1: the v1 census summary (condensed). Table 2: measured pesticides by census state and water type: studies, States, samples,
detection-frequency range and flag counts per benchmark (`pws.lit.summarise.table2`). Table 3: the top 30 registered families
by 2024-25 tonnage (ranked on the lower bound, upper bound shown) against studies that tested them, 2000-2014 and 2015 onward, 0
where never tested (`table3`); a measured sum counts every active of its IS 10500 row as tested (aldrin + dieldrin tests both).
Families that are not registered, not classified or not in the census are left out of Table 3 and named in its note. Samples in
Table 2 are counted once per study, State, district and family. Fig. 1: studies and detections by State beside the NFHS-5 and DPPQS ranks. Fig. 2: studies testing each
active against its tonnage rank, named-limit actives marked. Supplement: PRISMA 2020 flow and checklist, the full extraction table
with flags, the appraisal, studies sampled before 2000, the v1 census tables and the deviations log.

## Source versions

v1 census (code v1.0.0, doi 10.5281/zenodo.25133225); study 27 literature modules v0.1.0 (doi 10.5281/zenodo.25323584;
`src/pws/lit/PORTED.md`); NFHS-5 via the DHS API and the DPPQS State-wise file, both hashed in `data/source_register.csv`
(accessed 18 December 2026).

## What had been seen before registration

- The v1 results: of 346 registered non-biological actives, 11 (9 families) have a named IS 10500 limit and 33 are WHO assessed;
  311 families are covered by neither; rows naming an active with a named limit were 18.4 to 18.6% of 2024-25 chemical tonnage and
  rows naming one covered by neither 66.6 to 67.4%; 9 of the 18 IS 10500 rows are banned.
- The v1 literature check (12 December 2026): PubMed hits including monitoring studies of organochlorine residues in water
  (PMIDs 21409364, 18472552, 37581825) and a 2026 scoping review (PMID 42430166); the Centre for Science and Environment's 2003
  bottled-water analysis. No other measurement study was read.
- The pre-registration counts (PubMed 148 and Europe PMC 340 for the first strings; 149 and 342 for the registered strings);
  no record was retrieved, screened or read.
- The NFHS-5 and DPPQS State tables used for Question 8 (built and checked for completeness; not set against any measured data).
- The rule tests ran on small made-up fixtures only.

## Changed before registration

After the independent pre-freeze review of 18 December 2026 (code and plan), before any record was retrieved:
- Census states and v1 status are family-level (glyphosate, paraquat, 2,4-D and cypermethrin had been read as not registered
  because their census keys are salts or isomers); a new state `not_in_census` separates an unknown active from a banned one;
  every census key and every IS 10500 row name now resolves.
- Cell reading: blank, NaN, "ND", "<x", decimal commas, non-finite and negative values, Unicode units and ng/mL handled; a
  three-way `detected` and a `detection_unknown` state; unreadable cells give an `issue` note and `cannot_judge` instead of
  stopping the table; messy analyte names (BHC, 4,4'-DDT, "Aldrin+Dieldrin", "(total)") resolve; class totals are a kind.
- Table 2 counts samples once per study, State, district and family; Table 3 credits every member of a measured sum.
- Eligibility: `no_sampling_year_or_place` and `full_text_not_retrieved` added; era by first sampling year clipped to 2000, and a
  study whose sampling ended before 2000 is listed only; `duplicate_population` keep rule stated; the row is per State.
- Search: the remaining IS 10500 actives and the abbreviations OCP/OPP/BHC added (counts 491 against 488).
- Design items not carried: the Jal Jeevan Mission figure (not sought in this version: its coverage figures are a live
  dashboard, and NFHS-5 carries the drinking-water context); the 2021-22 to 2024-25 tonnage range in Table 3 (v1 holds family tonnage for 2024-25 only); a test of
  coinciding use and reliance (Question 8 is descriptive by the design's own call). The results release is code v2.0.0; this plan
  is v1.1.0.
