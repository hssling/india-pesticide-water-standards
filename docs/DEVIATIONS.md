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

## DEV-4 (18 December 2026): a title-and-abstract disagreement goes to full text, not to the adjudicator

Results seen: no (written before any record was retrieved). Plan v0.2 has a fresh adjudicator see both readings. At title and
abstract, a record that either reader includes goes to full text, where both readers read it again and the adjudicator settles
any disagreement there. Nothing a reader kept is dropped before the adjudicator could see it; the cost is more full-text reads.
A record both readers exclude is excluded, except that a double exclusion where either reader gave `review` is routed to
reference chasing (DEV-6).

## DEV-5 (18 December 2026): agency reports enter at full text

Results seen: no. The hand search lists Central Ground Water Board and Central Pollution Control Board reports. A report
qualifies only if it is a digital PDF (a text layer on at least 80% of pages; no OCR) whose text names at least one term of the
registered pesticide list (checked by code). Reports have no abstract to screen, so a qualifying report goes straight to the two
full-text readers and the adjudicator, under the same eligibility codes as every paper.

## DEV-6 (18 December 2026): reference chasing uses OpenAlex reference lists

Results seen: no. Plan v0.2 requires one level of backward reference chasing from every included study and every review. The
references are taken from each source's OpenAlex record (`referenced_works`), one uniform route for papers read from XML or PDF.
A reference with no PMID or DOI in OpenAlex cannot be screened and is counted, not chased. Records found by chasing go through
both readers at title and abstract and at full text, and are not chased further.

## DEV-7 (18 December 2026): verification disagreements are settled by the adjudicator

Results seen: no. Plan v0.2 has every value field re-read by a separate verifier but does not say what settles a disagreement
between the verifier and the reconciled extraction. A fresh adjudicator (`claude-sonnet-5-5`) reads the paper and settles each
disagreeing field; every change is logged with its before and after values in `data/lit/verification/corrections.csv`. A row
the verifier finds missing is added only by the adjudicator. A point the adjudicator cannot settle goes to the author check.

## DEV-8 (18 December 2026): full texts the author obtains through institutional access are read

Results seen: no extraction results; the title-and-abstract routes and which full texts the open sources returned were
known. Plan v0.2 reads open sources only. Of the 60 records routed to full text, the open sources returned text for 11; 43
of the other 49 are closed access (OpenAlex: Springer 21, Elsevier 15, others 7) and 6 are open access on sites that refused
the automated download. Reporting about 72% of the eligible papers as not retrieved would bias the evidence towards the few
publishers whose papers are open, so on the author's decision the papers not obtained openly are read from PDFs the author
downloads through institutional access (`17_fulltext.py --author-pdfs`, source `author_pdf`, files kept in the git-ignored
`data_raw/lit/author_pdfs/`). The author could not guarantee every paper: any still missing stays `full_text_not_retrieved`.
The PRISMA flow and the methods report how many full texts came from each route. The PDFs are not redistributed.

## DEV-9 (18 December 2026): chased records are screened only if they carry the registered search concepts

Results seen: no extraction results; the title-and-abstract routes were known. Plan v0.2 chases one level of references
from included studies and reviews, and sends every chased record through both readers. A dry run on the 88 reviews routed
`chase` returned 15,077 references, 13,965 of them new: about 40 times the registered search, roughly 13 million tokens to
screen, and almost all off topic (283 titles mention water and pesticides). On the author's decision, `19_chase.py` still
chases every source as registered but adds a chased record for screening only if it was published in 2000 or later and its
title or abstract carries a term of each of the registered search's water, India and pesticide blocks
(`data/search/measured_water.yaml`, matched by code as the search writes them; the measurement block is not required
because many chased records have no abstract). The dry run kept about 20. `outputs/lit/chase_log.csv` gives, per source,
the references, those without an identifier, the new records and those kept. Chasing still adds what the databases indexed
differently or missed; a chased paper whose title and abstract carry none of these terms is not screened.

## DEV-10 (18 December 2026): measured-name spellings met in the extraction resolve by chemical identity

Results seen: yes (the first analysis run listed 152 unmatched rows). Plan v0.2 resolves measured names through
`data/lit/analyte_aliases.csv` (each entry with a reason), then v1's resolver, then a census key, and leaves a name no
source knows unmatched. The first run on the 674 extracted rows left 152 rows unmatched, most of them spellings the
frozen tables did not hold: "pp-DDT", "endosulphan", "Σ HCH", "ΣDDTs", a trailing gloss ("α-Endosulfan (Endo I)"), "T-BHC",
"Hexaconazol", chlordane and heptachlor-epoxide isomers, and named transformation products of census actives (aldicarb
sulfoxide, fipronil sulfide and sulfone, desethyl- and desisopropyl-atrazine, metribuzin metabolites, endrin aldehyde).
The normaliser now reads `pp-`/`op-`/`4,4-`/`2,4-` before DDT, DDE and DDD as the isomer prefixes (never touching
2,4-D), and "endosulphan" as "endosulfan"; an unknown name is retried without a trailing parenthetical gloss, without a
plural s, and with a leading t- or Σ read as "total". 31 alias entries were added, each marked DEV-10 with its reason.
Every mapping rests on chemical identity alone, decided name by name without reference to any value or flag. Actives in
no census source (methoxychlor, hexachlorobenzene, mirex, strychnine, EPTC, DEET, monuron and others) stay unmatched and
are reported as such. Tests: `tests/lit/test_analytes.py` (`test_measured_spellings_resolve`,
`test_actives_in_no_census_source_stay_unmatched`, `test_existing_aliases_keep_their_meaning`).

## DEV-11 (18 December 2026): the author check was settled by blind adjudication, and two fields were re-read in every study

Results seen: yes (tables, figures and headline numbers had been built). Plan v0.2 re-runs a step when the author check
differs from the extraction in more than 5% of cells. The author completed the check of 60 rows and 20 exclusions
(`outputs/author-check-*/`, kept as received). Before any settling, 41.2% of row cells and 15 of 20 exclusion decisions
differed (`outputs/lit/author_check_summary.csv`). Of the 173 differing cells, 20 were the same value written another way and
24 were a unit on a row that reports no value. On the author's decision the other 129 cells and the 15 exclusions went to fresh
adjudicators (`claude-sonnet-5-5`), who read the papers and saw both readings as A and B in random order
(`docs/prompts/adjudicate_author_check.md`; `src/25_author_adjudication.py`; results in
`outputs/lit/author_adjudication.csv`).

- Error rate of the extraction after adjudication: 5.5% of applicable cells; sampling year 11.7% (7 of 60), sample count 17.9%
  (7 of 39), detected 1.7% (1 of 60), and none in maximum, unit, detection limit or detection frequency
  (`author_adjudication_rates.csv`). All 14 year and count errors were in one scanned paper (pmid:12053256), whose rows
  counted only the campaigns in which a pesticide was found.
- Three rulings of the controller replace an adjudicated value (`data/lit/verification/author_check_rulings.csv`): a sample
  count the paper does not print but that can be calculated stays blank (two papers), and "> 60% of sites" is not a detection
  frequency (one paper). Without them the sample-count rate is 38.5% (20 of 52) and the overall rate 10.1%; the same two
  fields are above 5% either way.
- Sampling years and sample counts were therefore re-read in all 30 studies by readers who did not see the extraction
  (`docs/prompts/reread_dates_counts.md`, `outputs/lit/reread_dates_counts.csv`): 140 of 153 group values agreed, and after
  adjudication one more value changed (a count blanked, pmid:39892144).
- Exclusions: 14 of the 15 were upheld as exclusions, including all 12 papers the author had marked include that state no sampling year.
  One (pmid:33038633, Patna and Ballia, 2019) was overturned: the author and both readers had excluded it, but its supplementary Table S1, which
  the full-text step had not retrieved, gives frequency and maximum for 27 pesticides. Two readers extracted it with the
  supplement and agreed on every value (`src/26_late_study.py`), and the values were matched to Table S1.
- The author's answers to the 31 open questions were applied. Every change is in `data/lit/verification/corrections.csv`
  (`author_check`, `author`, `controller`, `reread_adjudicator`).
