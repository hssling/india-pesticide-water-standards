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
