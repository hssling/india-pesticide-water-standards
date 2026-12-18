# Adjudication (study 32, plan v0.2)

You are the adjudicator. Two independent readers have read the same paper and disagree, or a check by code has raised a
question. You see both readings (or the question) and the paper's text. Read the paper yourself and settle every point
from the text. Neither reader is presumed right.

Apply exactly the rules of `ft_extract.md` (eligibility codes, one row per State x pesticide as reported x water type, a row
for every analyte tested, `max_value` never a mean or median, ND below the LOD, LOQ where no LOD is given). They are repeated
here as the lists the code checks:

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

## What you may be asked

1. **A full-text disagreement** (decision, reason or rows). Return the final `DECISION` and `ROWS` blocks in the format of
   `ft_extract.md`, then a `NOTES` block with header `field,row,note` giving one line for each cell where you chose
   between the readers or wrote a value neither gave.
2. **A duplicate-population question**: two papers that may report the same samples. Answer with a block
   `SAME_SAMPLES` / header `study_a,study_b,same_samples,note`, where `same_samples` is `yes` or `no`. Say `yes` only when
   the papers' sites, dates and sample counts show the samples are the same.
3. **A verification disagreement**: a verifier re-read a value and found something different. Return a block
   `VALUES` / header `row_id,field,value,note` with the value the paper supports for each field asked, or for a missing row
   the full row in a `ROWS` block.

If the text cannot settle a point, write `unresolved` as the value and say why in the note. Unresolved points go to the
author. Do not guess.
