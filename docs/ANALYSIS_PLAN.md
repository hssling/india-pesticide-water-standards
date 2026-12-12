# Study 32 Analysis Plan

**Version:** 1.0, frozen before any register-wide coverage run, consumption share or comparison is computed.
**Study:** India's registered pesticides against its drinking-water standards: a census of named limits and WHO coverage.
**Unit:** active ingredient (grouped in families). **Author:** Siddalingaiah H S, ORCID 0000-0002-4771-8285 (single author).
**Design:** `nexus_studies/docs/superpowers/specs/2026-12-13-pesticides-drinking-water-standards-design.md` (commit 5d1b524).

## Question and scope

Which registered active ingredients (CIB&RC section 9(3) list, 31 March 2026; banned, withdrawn, refused and restricted list, 31 October 2026) have a
named limit in India's drinking-water standard IS 10500, in the packaged-water standard IS 14543 and in FSSAI's packaged-water rule, and what the current
WHO guidelines say about each; what share of national chemical-pesticide consumption falls in each coverage state; which registered actives used in
volume are covered by neither a named Indian limit nor a WHO assessment; and how the limits compare for the named pesticides. This is a census of standards. It
uses no water data and makes no claim that any water is contaminated or that any pesticide needs a limit: WHO states that
routine monitoring of pesticides is generally not considered necessary. Wording is "named limit", "coverage" and "gap", never "unsafe", "contaminated", "exposure" or "risk".

## Instruments and the two readings of the packaged-water limit

IS 10500 is the headline instrument for questions 1 to 3 (it governs drinking water from any source, publicly supplied water included). IS 14543:2024 (BIS)
applies 0.1 ug/L to each pesticide and 0.5 ug/L in total to "pesticides as given in Annex D" (clause 5.4); FSSAI chapter 2.10 words the same limit generically
("pesticide residues considered individually") without a list. The BIS mark stopped being mandatory for packaged water on 17 October 2024, so FSSAI chapter 2.10
is the binding rule for product without the mark. Both readings are reported: the BIS text (Annex D list) and the FSSAI wording (a generic limit that covers
every pesticide as worded, so the packaged-water gap is nil by construction). Neither is chosen silently; the Discussion states the difference.

## Coverage states (never merged)

- IS 10500 and IS 14543 Annex D: `named_limit` or `not_covered`. FSSAI: `generic_by_wording` for every non-biological active, `named_limit` where it is also in Annex D.
- WHO (current edition only): `guideline_value` (Tables 8.14, 8.19); `health_based_value_only` (a numeric health-based value in the chapter 12 fact sheets for a chemical in Table 8.13);
  `no_value_established` (Tables 8.13 and 8.18, with the reason); `excluded` (Table 8.12); `not_covered`. The strongest state wins (guideline value, then health-based value, then no
  value, then excluded) and every entry is listed in the supplement (pyriproxyfen is in Tables 8.12 and 8.18).
- Biological products are `not_classified` in every regime and are listed only; WHO's Bti entries appear in the supplement only.
- "Not covered" is not "safe" and not "needs a limit". For WHO it means not in the pesticide Tables 8.12 to 8.19; WHO's Tables 8.10 and 8.11 (industrial and domestic chemicals) are outside the five pesticide tables used, so a banned active that
  appears there is flagged in the supplement instead of being assessed.

## Matching rules

- Coverage is assigned to families: an active and what the study 24 synonym table maps to it through `parent_for_mrl` (glyphosate and its salts; 2,4-D with its esters and salts).
  Matching goes through families, never through an exact-key membership test.
- The parent and metabolite rule: a row assesses only its named parent plus what the synonym table maps to it, or a curated alias with a reason; a metabolite or group row never assesses
  another active (WHO's ethylene thiourea row does not cover mancozeb; "DDT and metabolites" and "atrazine and its chloro-s-triazine metabolites" cover DDT and atrazine only). An isomer
  that the synonym table does not map (alpha-cypermethrin) is assessed through a curated alias (`data/assess_via.csv`) and never by widening.
- IS 10500 Table 5 has 18 rows, which are 17 actives (an active count is not a row count): the three HCH isomer rows share the technical `hch` key, lindane is separate, aldrin and dieldrin
  share one limit for the sum, and DDT stands for its isomers, DDE and DDD. Annex D defines phorate, methyl parathion and malathion together with their oxygen analogues, which Table 5 does not.
- Names that no source identifies are never guessed.

## Consumption

DPPQS pesticide-wise table, product tonnage as reported; chemical rows only (bio rows excluded from numerator and denominator); headline 2021-22 to 2024-25;
2025-26 provisional (16 States) and shown apart. A blank or text cell is not reported, not zero. Shares are ranges: lower bound = rows that name a single active, when that active is in the state (a mixture row is in no lower bound); upper bound =
every row naming one, mixtures at full weight, so a row naming actives of different states counts in each and the bounds need not sum to 100%. Bands beside the shares:
unidentified (a part of a name that cannot be identified; spelling variants are mapped through the curated list copied from study 30) and unregistered (identified actives that are not on
the registered list, for example dichlorvos, triazophos, captafol and simazine). DDT is registered but absent from the table, so shares are agricultural only and understate
public-health use. No active-ingredient tonnage and no per-hectare figure is computed.

## Outputs

Table 1: the 346 registered non-biological actives, which fall in 341 coverage families (the alpha-cypermethrin alias folds one family into cypermethrin), by coverage state in each regime and the overlap; both counts
are shown. Table 2: registered actives covered by neither a named Indian limit (IS 10500, whose family set equals Annex D's) nor a WHO
assessment (a WHO state other than `not_covered`), ranked by 2024-25 upper-bound product tonnage with the lower bound shown (product tonnage of the rows naming the active, not active-ingredient tonnage), with the study 30 highly hazardous pesticide flag and the study 24 food-use and residue-limit counts ("not in the census" shown apart from
zero pairs). Table 3: the 18 named rows with Indian status, limits in IS 10500, IS 14543 and WHO (guideline values and, separately, health-based values), and the ratios; the note states that
IS 10500 followed WHO's third edition (2008), so some differences reflect WHO's later revisions. Fig. 1: share of consumption by coverage state, as a range, by year. Fig. 2: the three limits for
the named pesticides on a log scale. Supplementary Table S1: the full coverage table with source locators, the transcription checks and the source versions.

## Source versions

IS 10500:2012 (Second Revision), reaffirmed 2023, with Amendments 1 to 4 (June 2015, September 2018, February 2021, November 2021); IS 14543:2024 (Third Revision); FSSAI Food Product
Standards chapter 2.10 Beverages, Version 2 (4 November 2024) and the scheme of testing of 17 December 2025; WHO Guidelines for drinking-water quality, fourth edition incorporating the first, second and
third addenda; study 24 census v1.0.2; study 30 classification v1.0.0; DPPQS table with 2025-26 provisional. Addresses, access dates and SHA-256 hashes are in `data/source_register.csv`. Page numbers are the PDF page numbers of the file named (IS 10500 p. 6 is printed page 4; IS 14543 Annex D p. 23 is printed page 21; WHO table pages are pages of the chemical-aspects chapter file and the health-based values are pages of the
full document). FSSAI chapter 2.10 words natural mineral water twice: the characteristics list says pesticide residue "below detectable limits" (p. 19) and the pesticide table gives 0.0001 mg/L each and 0.0005 mg/L in total (p. 20); both are recorded. The BIS
PDFs carry the downloader's account details in every footer: they are never committed or redistributed, only the transcribed tables are, and the tests that re-read them skip when the files are absent. A
revision of IS 10500 after the 2023 reaffirmation cannot be excluded from these files and is stated as a limit.

## What had been seen before registration

- The 18 rows of IS 10500 Table 5 and the 16 entries of IS 14543 Annex D (the same names, with the HCH isomers combined and oxygen analogues added), clause 5.4 and the FSSAI wording and scheme of testing.
- WHO Tables 8.12 to 8.19 and the chapter 12 health-based values for the Table 8.13 chemicals; that atrazine differs (IS 10500 2 ug/L, WHO 100 ug/L for atrazine with its metabolites) and that IS 14543's per-pesticide limit is looser
  than IS 10500's for alpha-, beta- and delta-HCH and aldrin/dieldrin.
- The study 30 classification and consumption shares, the DPPQS table layout and the curated spelling variants.
- A reviewer's feasibility check that rows naming the 18 listed actives are about 18 to 19% of 2024-25 chemical tonnage (about 15% in 2021-22) under study 30's rules, and that nine registered families carry an IS 10500 limit.
- The rule tests ran on the real register: coverage of named actives (for example chlorpyrifos named in both standards; mancozeb not covered by WHO's ethylene thiourea row), the WHO entry map (which of the 80 WHO entries match a universe active), the 18-row
  Table 3 ratios (including that 8 of the 18 rows have a WHO guideline value and that IS 14543 is looser for four rows) and that nine registered families carry an IS 10500 limit. No register-wide counts of gaps, no consumption shares by state and no Table 1 or Table 2
  were computed or written.
