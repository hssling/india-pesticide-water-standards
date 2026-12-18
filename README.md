# India's registered pesticides against its drinking-water standards: a census of named limits and WHO coverage

Code and derived outputs for a study by Siddalingaiah H S.

**Status:** version 1.0.0 released 12 December 2026 (doi 10.5281/zenodo.25133225), with the code, coverage tables, consumption shares, deviations log and the author check (docs/AUTHOR_CHECK.md). The analysis plan was frozen on 12 December 2026 before any outcome was analysed (v0.1.0, doi 10.5281/zenodo.25130030). The BIS standards are not redistributed; only transcribed tables are archived.

**Extension (v1.1.0, 18 December 2026):** analysis plan v0.2 (`docs/ANALYSIS_PLAN_v0.2.md`) adds published measurements of pesticides in Indian drinking water and its sources, set against the named limits, with NFHS-5 and DPPQS State context; registered before any search record was retrieved (DEV-3 in `docs/DEVIATIONS.md`); Zenodo doi 10.5281/zenodo.25343399. Literature-layer code is in `src/pws/lit/`. Zenodo refused uploads over about 1 MB on 18 December 2026, so that record holds the release archive as three byte-for-byte parts with a note on rejoining them.

**Measured layer (v2.0.0, 19 December 2026, doi 10.5281/zenodo.25397878):** the review set out in plan v0.2 has been run. PubMed and Europe PMC were searched on 18 December 2026; two language-model readers screened and extracted, every value was verified, and the author checked a random sample (DEV-4 to DEV-11 in `docs/DEVIATIONS.md`). 31 studies gave 701 result rows (700 analysed) from 14 States and Union Territories, judged against IS 10500, a 0.1 ug/L benchmark and WHO guideline values (`outputs/lit/`: `flagged_rows.csv`, `table2.csv`, `table3.csv`, `table4.csv` concentrations, `above_rows.csv`, `context_states.csv`, `prisma.csv`, `supp_S2.xlsx`; the run and every ruling are in `outputs/lit/PHASE2_REPORT.md`). Full texts and author PDFs are not redistributed and the extraction holds no text from the papers.

To rebuild the measured layer from the archived decisions: `PYTHONPATH=src python src/22_analysis.py`, then `src/23_figures.py`, `src/28_concentrations.py` and `src/27_supplement.py`; run the tests with `python -m pytest tests`.

## Data

CIB&RC lists of registered and banned pesticides (study 24 census, Zenodo 10.5281/zenodo.25091533), the Indian drinking-water standards IS 10500:2012 and IS 14543:2024, FSSAI packaged-water standards, WHO Guidelines for drinking-water quality, the study 30 classification and DPPQS pesticide-wise consumption (published documents). Unit-level survey files are not redistributed; obtain them from the original provider.
Only code and aggregate outputs are kept here.

## Layout

| Folder | Content |
|---|---|
| `docs/` | Analysis plan and data notes |
| `src/` | Analysis code |
| `outputs/` | Aggregate results tables (no unit-level data) |
| `tests/` | Checks of the data build and of the results |

## Licence

Code: MIT (`LICENSE`). Derived aggregate outputs: CC BY 4.0 (`LICENSE-DATA`).

## Citation

See `CITATION.cff`. Latest version: v2.0.0, doi 10.5281/zenodo.25397878; all versions: doi 10.5281/zenodo.25130029.
