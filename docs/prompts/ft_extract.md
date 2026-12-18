# Full-text eligibility and extraction (study 32, plan v0.2)

You are reading one paper or government report for a review of **measured pesticide concentrations in drinking water and
its sources in India**. Decide whether it is eligible and, if it is, extract every pesticide result it reports for water.

## Part 1: eligibility

Included: a primary measurement of at least one pesticide active ingredient in drinking water (tap, hand pump or borewell,
dug well, packaged) or a drinking-water source (groundwater, river, lake, reservoir, canal, pond) in India, with the place
and the sampling year stated, and with concentrations or detection frequencies reported.

Otherwise exclude it with the **first** code in this list that applies:

CODES
```
not_india
no_water_matrix
no_field_samples
modelling_only
review
no_pesticide_measured
no_quantitative_result
no_sampling_year_or_place
before_2000
not_english
duplicate_population
full_text_not_retrieved
```

- `no_quantitative_result`: pesticides in water are mentioned but no concentration or detection frequency is given.
- `no_sampling_year_or_place`: the paper never states when or where (at least the State) the water was sampled.
- `before_2000`: every sample was taken before 2000.
- `duplicate_population`: write this only if the paper itself says its samples are the same as those of another paper;
  give that paper in the reason. (Overlaps the paper does not state are found later, by code.)
- `full_text_not_retrieved`: the text you were given is not the paper (an abstract only, a landing page, a wrong paper).
- The other codes mean what they say. A review goes under `review`.

## Part 2: extraction (included papers only)

Write **one row per State x pesticide as reported x water type**, and a row **for every analyte the study tested,
detected or not**. A pesticide listed in the methods but never found still gets a row with `detected` = `no`.

COLUMNS
```
study_id
pmid_or_doi
state
district
sampling_start
sampling_end
water_type
n_samples
analytes_tested
analyte_reported
lod_value
lod_unit
detected
detection_frequency
central_value
central_type
max_value
value_unit
per_sample_counts_above_0_1
appraisal_sampling
appraisal_lod
appraisal_qaqc
appraisal_units
```

Rules for each column:
- `study_id`: the key you were given, unchanged, on every row.
- `pmid_or_doi`: the paper's PMID or DOI if printed, else empty.
- `state`: **one State per row**. A study across several States gives separate rows for each State, with that State's
  samples where the paper separates them. Only if the paper gives results pooled across States and never separates them,
  write `multiple` and list the States in `district` as `State: district; State: district`. Use the State's name as
  printed.
- `district`: the district or districts within that State, separated by `; `. Empty if not stated.
- `sampling_start`, `sampling_end`: years (YYYY) of the first and last sample. If only one year, write it in both.
- `water_type`: one of `tap`, `handpump_borewell`, `dug_well`, `packaged`, `groundwater_other`, `surface`. Use
  `groundwater_other` for groundwater not described as a drinking supply, and `surface` for river, lake, reservoir, canal
  or pond water. Untreated source water is never called drinking water.
- `n_samples`: samples of that water type in that State. Empty if not stated.
- `analytes_tested`: the total number of pesticides the study tested (the same on every row of the paper).
- `analyte_reported`: the pesticide exactly as the paper names it (an isomer, metabolite or sum stays as written: `p,p'-DDE`,
  `alpha-HCH`, `total DDT`, `aldrin + dieldrin`). Do not translate or merge names.
- `lod_value`, `lod_unit`: the limit of detection for that analyte and its unit. Where only an LOQ is given, write the LOQ
  here and note `LOQ` in `appraisal_lod`. Empty if neither is stated.
- `detected`: `yes`, `no`, or `unknown` when the paper does not say whether the analyte was found. "ND" or "BDL" means not
  detected (below the stated LOD; where only an LOQ is given, the LOQ is the threshold).
- `detection_frequency`: the percent (0 to 100) of samples in which it was detected. Empty if not reported.
- `central_value`, `central_type`: a mean or median and which it is (`mean`, `median`). Empty if none.
- `max_value`: the reported **maximum**, or where only a range is given, its upper end. It is **never a mean or median**:
  a paper reporting only central values or only detection frequencies leaves `max_value` empty. "<x" means a non-detect at
  x: write `<x` as printed.
- `value_unit`: the unit of `central_value` and `max_value` exactly as printed (ug/L, ng/L, mg/L, ppb, ...). A unit per
  kilogram (soil, sediment) means the row is not water: leave it out.
- `per_sample_counts_above_0_1`: only where the paper gives a value for each sample **and** its LOD is at or below
  **0.1 ug/L**: the number of samples above 0.1 ug/L. Otherwise empty.
- `appraisal_sampling`: `yes` if the sampling (sites, dates, collection) is described, else `no`; add a short note if needed.
- `appraisal_lod`: `yes` if an LOD or LOQ is stated, else `no`.
- `appraisal_qaqc`: `yes` if recovery, blanks, replicates or other QA/QC are reported, else `no`.
- `appraisal_units`: `yes` if the units are unambiguous, else `no`.

Read tables, figure captions and supplementary tables included in the text. Copy numbers as printed; do not convert units
and do not calculate anything. Write nothing you cannot find in the text: an empty cell is better than a guess.

## Output

Two CSV blocks, in this order, each with its header:

```
DECISION
key,decision,reason
<key>,include|exclude,<code and short note>

ROWS
study_id,pmid_or_doi,state,...   (all the columns above, in that order)
...
```

An excluded paper has a `ROWS` block with the header only. Quote any field that contains a comma.
