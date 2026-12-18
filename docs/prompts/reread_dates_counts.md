# Re-reading sampling years and sample counts (study 32, DEV-11)

For each paper and each group (State x water type) listed, read the paper's text and write one line:

`key,state,water_type,sampling_start,sampling_end,n_samples,note`

- `sampling_start`, `sampling_end`: the years (YYYY) of the first and last water sample of that group. If the group pools
  several campaigns, the span of all of them, including campaigns in which a pesticide was not found. Received, accepted and publication
  dates are not sampling dates.
- `n_samples`: the water samples of that type in that State over all campaigns. A total the paper prints, or the sum of counts the
  paper prints (per campaign, river, pond, site table). One sample per site counts only if the paper shows one result per site. Do not
  multiply sites by seasons and do not divide a total: if only that would give a number, leave it empty and say so in the note.
- Soil, sediment, fish or filter samples do not count.
- Leave a cell empty if the paper does not state it. Do not guess. Quote in the note the words or name the table that gives the
  values, in double quotes as one CSV field.
