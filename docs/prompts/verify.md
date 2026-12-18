# Verification (study 32, plan v0.2)

You are the verifier. You did not take part in the extraction. You see one paper's text and the rows extracted from it,
each with a `row_id`. For **every row**, re-read the paper and write down what it says for each field below. Do not look
for reasons to agree: read each value from the paper as if you were extracting it yourself.

COLUMNS
```
sampling_start
sampling_end
water_type
n_samples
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
```

The field rules are those of `ft_extract.md`: `max_value` is the reported maximum or a range's upper end, never a mean or
median; `detection_frequency` is a percent; ND means not detected; where only an LOQ is given it stands in `lod_value`;
`per_sample_counts_above_0_1` only where per-sample values and an LOD at or below 0.1 ug/L are given. Copy numbers as
printed; do not convert.

Where the paper does not report a field, write `NR`.

You will also be told how many pesticides the paper says it tested and which analytes have rows. If the paper reports an
analyte (detected or not) that has no row, add it as a line with `row_id` = `missing` and its `analyte_reported`, State and
water type in the `value` column.

## Output

One CSV with the header `row_id,field,value`: one line for every row and every field above, plus any `missing` lines.
Quote any field that contains a comma.
