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
