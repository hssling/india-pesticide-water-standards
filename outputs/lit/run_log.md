# Study 32 Phase 2 run log

Prompts frozen at commit 2b0e5e5 (18 December 2026), before any record was retrieved: docs/prompts/ta_screen.md, ft_extract.md, adjudicate.md, verify.md.

## Search run (Task 5), 18 December 2026

- Europe PMC returned HTTP 503 on the registered query from 12:57 to 13:58 (7 probes); simple queries failed intermittently too.
  The query was not changed. It returned 200 at about 14:02 and the search was run then.
- PubMed 149 hits, 149 retrieved; Europe PMC 342 hits, 342 retrieved; 491 combined (stop rule 1,000: not triggered);
  356 after de-duplication (both 133, Europe PMC only 207, PubMed only 16). Query hashes 241c7000d48eec6f and
  900a6b7f04739918, as registered in plan v0.2.
- Agency report register: 10 candidates; 6 CGWB reports go to full text; 4 CPCB pages served HTML, not a PDF
  (not_retrieved).

## Title-and-abstract screening (Task 7), 18 December 2026

- 356 records in 12 batches per pass; pass 1 sonnet (12 agents), pass 2 haiku (12 agents), run in parallel, each pass
  blind to the other. No agent was stopped by the safety filter; no batch was re-split.
- Agreement 98.6%, Cohen's kappa 0.948 (n = 356); 5 include/exclude disagreements, all routed to full text (DEV-4).
- Routes: full_text 60, chase (reviews) 88, exclude 208 (not_india 65, no_water_matrix 56, no_field_samples 42,
  no_pesticide_measured 40, modelling_only 4, before_2000 1).

## Retraction check and full-text retrieval, round 1 (Task 8), 18 December 2026

- Retraction check (PubMed, Crossref): 60 records, none retracted.
- Open sources: 11 of 60 papers obtained (OpenAlex OA PDF 5, PMC 4, Europe PMC OA 2) plus 6 CGWB agency reports; 49 not
  obtained. OpenAlex: 43 of the 49 closed access, 6 open access on sites that refused the automated download.
- DEV-8 (author's decision): the author downloads what institutional access allows into data_raw/lit/author_pdfs/, named as
  in outputs/lit/fulltext_needed.csv; round 2 is run with --author-pdfs.

## Full-text extraction, round 1 (Task 9), 18 December 2026

- 17 full texts (11 papers obtained openly, 6 CGWB reports), ids F0001-F0017; pass 1 sonnet, pass 2 haiku, blind to each other.
- First collect: 78 rows of pass 2 F0005 rejected (State 'Kashmir Valley'); the same reader fixed it to 'Jammu and Kashmir'; collect then clean.
- Decisions agreed on all 17 (include/exclude): 6 include, 11 exclude (no_pesticide_measured 6 = all CGWB reports, no_sampling_year_or_place 3, no_quantitative_result 1, not_india 1).
- Rows agreed for 1 paper (F0004, 24 rows); 5 papers adjudicated (sonnet): 144 rows. Total 168 rows.
- 4 cells left `unresolved` by the adjudicator (detection_frequency: F0008 x3 denominator 26 vs 29; F0001 p,p'-DDE text vs table) -> author.
- 49 papers not obtained -> full_text_not_retrieved until the author's PDFs (DEV-8) arrive.

## Author PDFs (DEV-8) and open-access re-check, 18 December 2026

- Author supplied 29 PDFs (27 papers; 2 duplicate copies). Saved under author-year names; mapped to keys by first author and a title check (all 29 titles matched); map in data_raw/lit/author_pdfs_map.csv (not committed).
- pmid:34796443 is a correction notice (author-name fix only); its original article is pmid:34661836 (F0006).
- Two scans (pmid:12053256, pmid:15768514) read by Tesseract OCR, at the rotation giving the most readable text (a sideways landscape table).
- 22 papers still missing. Re-checked on Unpaywall and the Semantic Scholar open-access index (generic client email, no personal data): 19 have no open copy; 3 have one (pmid:31382184 publisher PDF, ScienceDirect; pmid:35151754 and pmid:39824274 SSRN preprints, submitted version) but every host refused automated download (HTTP 403). Google Scholar not queried (automated queries are against its terms).

## Full-text extraction, round 2 (Task 9), 18 December 2026

- 30 more texts (27 author PDFs; 3 open-access PDFs the author downloaded in a browser after automated download was refused), ids F0018-F0047; same two-pass, blind design.
- Several replies sent back once to the same reader: groups under one State x water type x analyte (river+pond, two hand-pump groups, several years) pooled by the ledgered rule; one row had 22 cells.
- Two scans (F0040, F0044) re-read after the OCR fix; F0044's table is badly scrambled, so only unambiguous values were kept and 9 cells are unresolved.
- Final (rounds 1+2): 47 texts read; 25 included, 588 rows (36 agreed by both readers, 552 settled by the adjudicator); excluded 21 read texts (no_pesticide_measured 7, no_sampling_year_or_place 9, no_quantitative_result 2, before_2000 1, no_water_matrix 1, not_india 1) plus the correction notice; 19 papers not obtained.
- 30 cells unresolved (max_value 9, appraisal_sampling 7, lod_value 4, detection_frequency 4, detected 1, central_value 1) -> author check.

## Reference chasing, one level (Task 10, DEV-6, DEV-9), 18 December 2026

- 113 sources (25 included studies, 88 title/abstract reviews; no full-text review exclusions): 16,316 references, 375 without PMID/DOI, 14,896 new to records.csv; 21 kept by the DEV-9 concept filter (2000+, water AND India AND pesticide terms).
- Title/abstract (C0001-C0021, sonnet + haiku): agreement 95.2%, kappa 0.877; routes full_text 16, chase 3 (reviews; not chased again, one level), exclude 2.
- Retraction check of the 16: all not_retracted (16_retractions now checks records that reach full text later the same day).
- Full text: 3 obtained openly (OpenAlex), 13 not obtained -> list for the author (outputs/lit/fulltext_needed_chase.csv).

## Full-text round 3 and chase extraction (Task 10 close), 18 December 2026

- Author PDFs round 3: 3 search papers (F0048-F0050) and 9 chased papers (G0004-G0012); with 3 open chased texts, 12 chased full texts (G0001-G0012). 20 records remain full text not retrieved (16 search, 4 chase).
- Search set: F0048 and F0050 excluded by both readers (no_sampling_year_or_place); F0049 (Vadodara, 2008-09) included, 36 rows after adjudication.
- Chase set: included G0002 (Yamuna, Delhi; 8 rows), G0004 (Gorakhpur; 11 rows), G0006 (Tapi, Surat; 6 rows), G0009 (Chhindwara; 18 rows). Excluded G0001, G0003, G0005, G0007, G0008, G0010, G0011 (no_sampling_year_or_place; G0007's study period applied to rainfall and modelling, not water collection) and G0012 (review).
- Totals: 30 included papers, 667 rows; 48 cells unresolved for the author check (n_samples 18, max_value 9, appraisal_sampling 7, lod_value 4, detection_frequency 4, value_unit 4, detected 1, central_value 1).

## Studies, duplicate populations and verification (Task 12), 18 December 2026

- Studies: 30 included; none sampled only before 2000. Two candidate duplicate pairs (Unnao 2003, two papers by one group; West Bengal 2014-16, two groups) were adjudicated (sonnet): neither reports the same samples. No study dropped.
- Verification: all 667 rows re-read by six sonnet verifiers who did not extract them. 1,181 field differences; 979 differed only in spelling (a month written with the year, unit spelling, Greek letters in analyte names) or were a unit on a row with no value, and were dropped by code before adjudication. The other 202 points went to four fresh sonnet adjudicators.
- Corrections applied (adjudicator): max_value 10, detection_frequency 7, analyte_reported 6, value_unit 4, lod_value 4, detected 2, n_samples 2, sampling_end 2; 7 rows added (missing analytes confirmed). Controller: 6 detection_frequency lower bounds (">60") blanked. Rows now 674.
- Unresolved for the author: 24 verification points (n_samples 18 in one study, detection_frequency 4, max_value 1, central_value 1) plus the extraction's unresolved cells. Singh & Gupta 2002 (Jaipur, scanned) goes to the author whole.
- Code: spelling-only filter (check.formatting_only); detection limits printed as a range now read as their upper end in the analysis.

## Author check settled (DEV-11), 18 December 2026

- Scored: 41.2% of row cells and 15/20 exclusions differed. 129 cells and 15 exclusions adjudicated blind (4 sonnet adjudicators).
- Adjudicated error rate 5.5%; sampling year 11.7%, sample count 17.9% -> both re-read blind in all 30 studies (140/153 agree; 7 points
  to a fresh adjudicator; one count blanked).
- pmid:33038633 added from its supplement (two readers, 27 rows): 31 studies, 701 rows. Tables, figures and headline rebuilt.
