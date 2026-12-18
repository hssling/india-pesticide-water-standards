# Title-and-abstract screening (study 32, plan v0.2)

You are screening bibliographic records for a review of **measured pesticide concentrations in drinking water and its
sources in India**. You see only each record's title and abstract.

## What the review includes

A primary study that **measured at least one pesticide active ingredient** in field samples of:
- drinking water: tap or piped water, hand pump or borewell, dug well, packaged or bottled water; or
- a drinking-water source: groundwater, river, lake, reservoir, canal or pond water;

**in India**, with samples taken from 2000 onward. Government reports count as studies. A study that also measured soil,
sediment, food or fish is included if it measured water as well.

## How to decide

Exclude a record **only when the title and abstract make one of the codes below certain**. If you are unsure, include it:
the full text will be read by two readers. An abstract that is missing or short is not a reason to exclude.

Give the **first** code in this list that applies:

CODES
```
not_india
no_water_matrix
no_field_samples
modelling_only
review
no_pesticide_measured
before_2000
not_english
duplicate_text
```

- `not_india`: no samples from India (a study of several countries that includes Indian samples is included).
- `no_water_matrix`: only soil, sediment, food, biota, air or human samples; no water.
- `no_field_samples`: method development or validation only, or spiked laboratory samples only.
- `modelling_only`: predicted or modelled concentrations with no measurement.
- `review`: a review, meta-analysis or commentary with no new measurements. Name the review in the reason, for example
  `review: scoping review of organochlorines in Indian groundwater`. Reviews are not included, but their reference lists
  are followed up, so mark every review you see.
- `no_pesticide_measured`: water was measured, but for other contaminants only (metals, fluoride, nitrate, microbes).
- `before_2000`: the abstract states that every sample was taken before 2000.
- `not_english`: the article itself is not in English.
- `duplicate_text`: the same text appears twice in this batch. Write `duplicate_text` followed by the id of the copy you
  keep, for example `duplicate_text T0012`.

## Output

Return one CSV file with the header `id,decision,reason` and exactly one row for every record in the batch, in any order.
- `decision` is `include` or `exclude`.
- For an exclusion, `reason` starts with one code from the list above. For an inclusion, `reason` may be empty or a short
  note.
- Quote any field that contains a comma.

Do not skip a record. Do not add records that are not in the batch.
