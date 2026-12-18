# Adjudicating the author-check differences (study 32, DEV-11)

Apply `adjudicate.md` (its case 3) and the column and eligibility rules of `ft_extract.md`, both in this folder. Two readers,
A and B, differ. The order of A and B is random at every point and says nothing about who is right. Both may be wrong.

For every point:
1. Read the paper's text (in full; long files in parts) and decide from what the paper prints. Where page images are given, the
   text is garbled OCR: decide from the images.
2. Write the value the paper supports, copied as printed, no unit conversion and no calculation. `n/a` means the paper gives nothing
   for that field, or the field does not apply.
3. `sampling_start` is the year (YYYY) of the first sample of that row. `n_samples` is the number of samples of that water type in
   that State, not the number of sites, unless the paper shows one sample per site. `max_value` is never a mean or median. Use `<x`
   if the paper prints it. An LOQ counts as `lod_value` only where no LOD is given. An LOD the paper gives for all
   pesticides together, or as a range, counts for each of them.
4. If the two readings say the same thing in another form (a range and its upper end, ppb and ug/L), use the form the rules ask for
   and write `same` at the start of the note.
5. If the text cannot settle it, write `unresolved` and say why. Do not guess.

Then look at the list of all row_ids of the paper. Where a value you settled (a year, a sample count, a detection limit) clearly applies
to other rows of the same paper too, add a line for each of those rows, with `carried` at the start of the note.

Reply for a C-prompt (quote every field that contains a comma; no blank lines inside the block):

```
VALUES
row_id,field,value,note
...
```

Every point asked must have a line. The note must quote the words or name the table the value comes from.

Reply for an E-prompt (eligibility). Search the whole text, including table captions and footnotes, for the sampling date. A received,
accepted or publication date is not a sampling date. A year stated for the sampling anywhere in the paper is enough. If excluded, give the
first code in the list of `ft_extract.md` that applies:

```
DECISION
key,decision,reason
<key>,include|exclude,"<code if excluded>: <the quoted words that settle it>"
```
