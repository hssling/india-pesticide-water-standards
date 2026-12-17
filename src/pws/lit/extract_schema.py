"""The extraction form for measured concentrations (study 32 extension, plan v0.2). One row per study x pesticide as
reported x water type; a row exists for every analyte the study tested, detected or not."""
EXTRACTION_FIELDS = (
    "study_id", "pmid_or_doi", "state", "district", "sampling_start", "sampling_end", "water_type", "n_samples",
    "analytes_tested", "analyte_reported", "lod_value", "lod_unit", "detected", "detection_frequency", "central_value",
    "central_type", "max_value", "value_unit", "per_sample_counts_above_0_1", "appraisal_sampling", "appraisal_lod",
    "appraisal_qaqc", "appraisal_units",
)
