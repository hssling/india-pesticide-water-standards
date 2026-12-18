# Study 32, Phase 2 report: measured pesticides in Indian drinking water and its sources

Plan v0.2 (code v1.1.0, doi 10.5281/zenodo.25343399). Built 18 December 2026 on branch `phase2`. All numbers below are read from the
files named beside them; nothing here is typed by hand.

## 1. Counts at each stage (`outputs/lit/prisma.csv`, Fig. S1)

- Identified: PubMed 149, Europe PMC 342, agency reports 6, reference chasing 21.
- Database records after de-duplication: 356; screened at title and abstract by two readers: 377 (search and chase sets).
- Title-and-abstract agreement, search set: 98.6% of 356 records, kappa 0.948.
- Title-and-abstract agreement, chase set: 95.2% of 21 records, kappa 0.877.
- Excluded at title and abstract: 210; reviews kept only for reference chasing: 91; retracted: 0.
- Sought for full text: 82; not retrieved: 21; assessed: 61.
- Excluded at full text: 31 (not india 1, no water matrix 1, review 1, no pesticide measured 7, no quantitative result 2, no sampling year or place 18, before 2000 1).
- Duplicate populations: 2 candidate pairs adjudicated, none the same samples. Sampled only before 2000: 0.
- Included: 30 studies, 674 result rows (State x pesticide as reported x water type).
- Verification: every row re-read by a verifier who did not extract it; 1,181 field differences, 979 spelling only (dropped by code),
  202 adjudicated: 44 corrections, 7 rows added, 6 lower-bound frequencies blanked (`data/lit/verification/corrections.csv`).

## 2. Headline numbers (`outputs/lit/headline.json`; tables in `outputs/lit/`)

- 30 studies from 14 States/UTs (Fig. 1; `context_states.csv`). Pesticide families measured: 75; detected at least once: 48.
- Detected families by census state: named IS 10500 limit 7, WHO value only 5, registered with neither 22, not registered 14.
- Detected rows in drinking water (tap, handpump/borewell, dug well): named IS 10500 39, WHO only 2, neither 12, not registered 80, class totals 2, unmatched 8.
- Drinking-water rows vs the IS 10500 limit: above 43, not above 22, cannot judge 145 (source water: above 59, not above 63, cannot judge 342).
- Drinking-water rows vs the 0.1 ug/L benchmark: above 59, not above 49, cannot judge 102 (source water: above 101, not above 167, cannot judge 196).
- Drinking-water rows vs the WHO guideline value: above 17, not above 17, cannot judge 176 (source water: above 15, not above 35, cannot judge 414).
- Of the 30 highest-tonnage families (DPPQS 2024-25), 9 were never measured in any included study, and 13 not since 2015 (Table 3, Fig. 2).
- Studies that tested a pesticide with a named IS 10500 limit: 26; studies that tested a top-30 pesticide without a named limit: 8.
- Panel incomplete after verification (fewer rows than analytes the paper says it tested): 1 study.
- These are provisional until the author check below is scored.

## 3. Deviations used (`docs/DEVIATIONS.md`)

- DEV-4: title-and-abstract disagreements go to full text. DEV-5: agency reports enter at full text. DEV-6: chasing uses OpenAlex reference lists.
- DEV-7: verification disagreements are settled by the adjudicator. DEV-8: full texts obtained by the author through institutional access are read (author PDFs).
- DEV-9: chased records screened only if they carry the registered search concepts (21 of 14,896 new references).
- DEV-10 (results seen: yes): measured-name spellings resolve by chemical identity; unmatched rows 152 -> 42.

## 4. Rulings (from the execution ledger, in order)

- Task 1: Ruling: AUTHOR_FIELD_COLUMNS kept as an identity map (study 32 field = extraction column) — scorers and author_key keep one shape — none. Ruling: ported test_check default-field tests moved to study 32 fields; generic verify_compare tests pass their own field list — tests still exercise the comparison — none.
- Task 2: Ruling: results pooled across States and never separated are written state = multiple, States listed in district — the spec's per-State unit cannot hold them and assigning them to one State would misattribute samples — such rows count in Table 2 but toward no single State in the State context (Task 9 validate_rows must allow 'multiple').
- Task 3: Ruling: public-address guard (every address and redirect must be global; http/https only; 50 MB cap) instead of the host allowlist named in Phase 1 follow-ups — an allowlist would refuse open PDFs on unlisted publisher hosts — none for safety. Ruling: sections() also keeps tables in <back> outside <ref-list> (appendix tables), beyond the plan's floats-group — supplementary concentration tables sit there — slightly longer text. Ruling: dropped ported test_dev_5 (reads study 27's own DEVIATIONS text) — not study 32's — none.
- Task 4: Ruling: 13_search.py is a slim rewrite of study 27's 02_search.py (registered-hash check, count-only stop rule, retrieve, dedupe, write) without its count-band and handsearch-overwrite guards — study 32 has one search pair and no journal hand search in the pool before it — a re-run overwrites records.csv (report rows must be re-added by 14_reports.py). Ruling: reports.assess decides not_retrieved/not_digital/no_pesticide_results/full_text by code — DEV-5 — none.
- Task 5: Ruling: agency-report candidates were listed by web searches restricted to cgwb.gov.in and cpcb.nic.in (CPCB's site renders by script; no static list) — the plan's 'list the digital reports on the sites' could not be done by reading index pages — the hand search may miss reports not indexed by the search engine; disclosed in each register note. Ruling: a download that is not a PDF (CPCB's old wqm addresses now serve the new site's HTML) is not_retrieved, and leading whitespace before %PDF is accepted — tests RED→GREEN in test_reports — none.
- Task 6: Ruling: Task 6 code written while Task 5's search waits on a Europe PMC outage (503 on the registered string) — code is fixture-only and independent — none.
- Task 6: Ruling: 15_ta_batches.py takes an explicit 'write' action (write|collect) rather than a bare call — an accidental bare run cannot overwrite batch files — none. Ruling: agreement.csv gains a 'stage' column (title_abstract now, full_text later) — one table for both stages — none.
- Task 8: code part done ahead of its run (Europe PMC outage). Ruling: retractions written to data/lit/retractions.csv (plan File structure) without study 27's retry-in-place mode; a later dated block re-checks all — simpler, still never drops unreachable — none. Ruling: agency reports are not retraction-checked (no PMID/DOI) — none.
- Task 9: Ruling: ft.state_of is a wider State resolver than context.canonical (frozen for NFHS) — reader spellings (Orissa, NCT of Delhi) must not count as disagreements — cost if wrong: an unknown alias sends a paper to redo, never silently mismatches
- Task 9: Ruling: agency reports join the search set at full text, read from agency_reports.csv decision=full_text (DEV-5) — same register 17_fulltext reads — none
- Task 11: Ruling: search records lacked authors; added `authors` (surnames) to Record, parsers, dedupe and records.csv before the search ran — the duplicate check needs "a shared author surname" from the search record — cost if wrong: none to the registered queries (strings and hashes unchanged); records.csv gains a column
- Task 11: Ruling: n_samples per study = sum over State x water-type strata of the stratum's maximum n_samples — analyte rows repeat their stratum's sample count, so a plain sum over rows would multiply it — cost if wrong: a study that tested different samples per analyte within one stratum is undercounted (only used for keep_one ordering and description)
- Task 11: Ruling: before_2000 = sampling ended before 2000 (sampling_end, else start) — brief's wording — none
- Task 11: Ruling: verifier lines for rows not sent (`missing` or unknown row_id) go to the adjudicator; an adjudicator-confirmed missing row is added from a ROWS block and logged in corrections.csv as field "row" / "added" — brief requires never silently added — none
- Task 11: Ruling: adjudicator `unresolved` values change nothing and go to data/lit/verification/unresolved.csv for the author hold — adjudicate.md says unresolved points go to the author — none
- Task 13: Ruling: prisma.counts gains optional rows= (included_rows needs them) and log= (search_log retrieved counts give the pre-dedupe identified numbers; without it, records carrying each source) — the brief's signature cannot count rows — none
- Task 13: Ruling: Table 1 keeps the is10500, who and overlap regimes; annexd and fssai rows dropped (they repeat the is10500 counts) — "condensed" per spec section 6 — cost if wrong: the supplement still carries v1 Table 1 in full
- Task 13: Ruling: "detected" everywhere in headline/context = detection_0_1 == detected — one detection definition; the 0.1 benchmark's state equals the others' when detected — none
- Task 13: Ruling: outputs/lit/flagged_rows.csv written (values only) for figures and the author check — none
- Task 13: Ruling: J&K DPPQS 2024-25 value kept in the table, flagged in dppqs_note, ranks still computed — Task 6 Phase 1 ruling (flag, do not drop) — cost if wrong: J&K's rank misleads in Fig. 1 unless the note travels with it
- Task 15: Ruling: check.write_sample carries every value, so it writes the deposited draw record (author_check_draw.xlsx, not for the author); the author gets a separate blind workbook (rows / exclusions / unresolved / instructions) — the brief requires a blind workbook and write_sample's sheet is not — cost if wrong: none (draw ids identical in both)
- Task 15: Ruling: State, water type and analyte identify each sampled row, so the author is shown them and rows are scored on the other 7 AUTHOR_CHECK_FIELDS — scoring a field the author is shown would be circular — cost if wrong: a wrong State/water type/analyte is caught only by the verifier and the adjudicator, not by the author check
- Task 15: Ruling: papers excluded as full_text_not_retrieved are left out of the exclusion sample — there is no text to re-read — none
- Task 15: Ruling: brief test "19 applicable rows and 2 errors does not trigger" holds only when the overall cell rate stays <=5%; with one field 2/19 is 10.5% overall and the overall rule redoes it (check.fields_to_redo docstring) — test built on a 60-row, 2-field key — none
- Task 14: Ruling: palette = v1's blue #2a78d6 and orange #c8641e (validator: all checks pass, CVD dE 26.0); Fig. 1 ranks as a grey sequential cell table beside the study bars (descriptive, no correlation) — matches v1 figures; grey avoids implying a category — none
- Task 14: Ruling: PRISMA figure shows full_text_not_retrieved once (as "Not retrieved"), not again among full-text exclusions; prisma.csv still lists it as an exclusion code — 18_ft_batches records not-obtained papers as full_text_not_retrieved decisions, so both counts are the same papers — cost if wrong: none (csv unchanged)
- Task 14: Ruling: J&K "?" marks only its DPPQS 2024-25 rank; census family keys shown with chemical capitals (2,4-D, MCPA, DDT, HCH, DDVP) — PNG read: other two J&K ranks were wrongly marked; "2,4-d" read wrongly — none
- Task 10: Ruling: chased records get key pmid: first, else doi: (dedupe's keying); references OpenAlex cannot return count as without_identifier; no contact address sent to OpenAlex (privacy rule) — none
- Task 8: Ruling: author PDFs with image-only pages are read by Tesseract OCR (2 papers: singh2002, singh2005) — dropping them would lose two early drinking-water/groundwater studies; OCR errors (e.g. beta->8) are left to the readers and verifier — cost if wrong: an OCR-misread digit survives to the author check
- Task 8: Ruling: author saved 27 PDFs under author-year names; mapped to keys by first-author surname + title match (29/29 titles 100%), copied to key names, map in data_raw/lit/author_pdfs_map.csv; 2 duplicate copies unused; bhattacharyya2021 is the correction notice (name fix only) and is read as such — cost if wrong: none found, titles all matched
- Task 9: Ruling: ft_extract.md fixes one row per State x analyte x water type but not how to pool several reported groups (sites, years, sub-sources) under one key; pooled as: max_value = highest printed maximum, detected yes/no/unknown by any/all, central_value and detection_frequency empty unless the paper gives a pooled figure, n_samples = sum only if every group count is stated, sampling dates span all groups, groups named in appraisal_sampling; sent back to the same reader (F0021 p2 cell count; F0027 p1+p2, F0041 p2, F0044 p1+p2 duplicates) — matches what the adjudicator already did for seasonal tables (F0026, F0030) — cost if wrong: a group-level exceedance is visible only through max, not per group
- Task 9: Ruling: F0024 adjudicator wrote water_type=unresolved; key fields (State, water_type, analyte) cannot be unresolved, so set to surface (both readers) and moved the question to appraisal_sampling=unresolved with a NOTES line for the author — cost if wrong: none, the author decides inclusion
- Task 9: Ruling: adjudicator derived detection_frequency as count/n in F0035/F0041; ft_extract says do not calculate, so asked it to blank those (counts kept in appraisal_sampling), consistent with F0024/F0027 — cost if wrong: frequency for per-sample tables must be computed later from counts if wanted
- Task 15: Ruling: author-check unresolved sheet read only verification/unresolved.csv, so full-text adjudicator 'unresolved' cells never reached the author; fixed test-first (extraction_unresolved) — cost if wrong: none
- Task 10: Ruling: 16_retractions skipped a whole date once checked, so chased records reaching full text later that day were never checked; fixed test-first to check only the day's new keys — cost if wrong: none
- Task 12: Ruling: verifiers also told the pooling rule (max over groups; frequency/central NR unless a pooled figure is printed; n summed only if all counts stated) and the no-calculation rule — the frozen verify.md predates the pooling ruling, so without it every pooled row would read as a disagreement — cost if wrong: a pooling error shared by extractor and verifier is not caught (the adjudicator still sees the text)
- Task 12: Ruling: verifier points that differ only in spelling (date with month vs year, unit spelling, Greek/prime analyte names) or a unit left blank on a row with no value are dropped before adjudication (check.formatting_only + 21_verify._no_consequence, test-first) — 979 of 1,181 points were such; ppb vs ug/L and blank-unit-beside-a-value still go — cost if wrong: a month-level date difference is not recorded (the analysis uses years only)
- Task 12: Ruling: verification adjudicators told to map free-text verifier water types to the vocabulary and never write unresolved in key fields (validate_rows rejects it) — same rule as full-text adjudication — none
- Task 12: Ruling: three adjudicator ROWS blocks had a wrong header (extra row_id; last 3 appraisal columns unnamed) and V0005 put notes inside appraisal_sampling cells; controller repaired the headers and moved the notes, no value changed — cost if wrong: none (cells checked 23 per row)
- Task 12: Ruling: detection_frequency ">60" (a lower bound for a group of pesticides, Duttagupta 2020) blanked by the controller and logged in corrections.csv (by=controller) — a bound is not a frequency; V0026's adjudicator blanked the same wording — cost if wrong: six groundwater rows lose a "more than 60% of samples" statement (kept in the paper's text)
- Task 12: Ruling: a detection limit printed as a range stands for its upper end, and an unreadable LOD is issue lod_unparsed that never blocks judging a measured maximum (summarise._lod_to_ug, test-first) — 46 rows had range LODs, which made every benchmark flag cannot_judge — cost if wrong: a non-detect with a range LOD straddling a benchmark is treated as LOD-high (conservative)
- Task 12: Ruling: a verbal "present in all samples" / "not detected in any sample" was accepted as 100 / 0 where extractor and adjudicator both read it so (V0012, V0030), and left blank where the adjudicator left it blank (V0029) — rule followed paper by paper, not normalised — cost if wrong: detection_frequency is descriptive only (Table 2 ranges), not used for any flag
- Task 12: Ruling: V0005 (Singh & Gupta 2002, Jaipur) Table 1 is garbled OCR and its year/column assignment was reasoned by the adjudicator; the whole paper goes to the author check with its PDF — cost if wrong: Rajasthan pre-2005 rows mis-dated
- Task 16: Ruling: 152 rows unmatched on the first real run, mostly spellings; DEV-10 (results seen: yes) adds normaliser rules, retry variants and 31 identity aliases, test-first; 42 rows stay unmatched (actives in no census source; 'total aldrin' ambiguous) — cost if wrong: a wrong alias would move rows between census states; every alias is chemical identity only
- Task 16: Ruling: a retrieved text the readers find is not the paper (F0018, a correction notice) counts as not retrieved, not assessed (prisma.counts, test-first); the paper added to fulltext_still_missing.csv — PRISMA showed 62 assessed but only 61 accounted for — none
- Task 16: Ruling: unresolved points listed by both the full-text and the verification adjudicator are one question with both notes (test-first); two scanned papers (Jaipur F0044, Unnao F0040) get one whole-table question each, written to verification/unresolved.csv with id 'controller' — OCR errors would be shared by extractor and verifier — cost if wrong: the author spends time on two tables

## 5. The author check (the single author hold)

Workbook: `outputs/lit/author_check_workbook.xlsx` (blind: it shows no extracted value). Papers are opened from the link in each row;
PDFs you saved are in `data_raw/lit/author_pdfs/`.

- Sheet `rows` (60 rows, seed 32, stratified by water type): for the State, water type and analyte shown, write what the paper reports in
  each blank column. Copy numbers as printed; write n/a where the paper gives none.
- Sheet `exclusions` (20 papers excluded at full text): write include or exclude, and the reason code if exclude.
- Sheet `unresolved` (34 questions): write your reading in `answer`. 18 of them are one question about one paper (Chhindwara sample count);
  two ask you to check a scanned table against its PDF (Jaipur 2002, Unnao 2005).
- Save the filled workbook under a new name and say where it is. Scoring: `24_author_check.py score <file>`; an overall cell error
  rate above 5%, or a field above 5% with at least 20 applicable cells, re-runs only that step, logged as a DEV entry.

Still missing full texts (optional, `outputs/lit/fulltext_still_missing.csv`): 21 papers, including the real paper behind a correction notice.
