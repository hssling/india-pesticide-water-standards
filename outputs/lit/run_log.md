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
