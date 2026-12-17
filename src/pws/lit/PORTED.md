# Ported literature modules

Copied 18 Dec 2026 from study 27 (`hssling/india-pesticide-health-evidence-map`, tag v0.1.0, doi 10.5281/zenodo.25323584) with imports renamed `pem` -> `pws.lit`.
SHA-256 below is of the file at the tag, before renaming.

| file | source path at v0.1.0 | sha256 at tag |
|---|---|---|
| __init__.py | src/pem/__init__.py | dfd3ad9d2c8c67b48cb94404cb13bf6599c4892ef5c8693ace640a60e75cff99 |
| fetch.py | src/pem/fetch.py | f82afd75bc03a7d09d7be4a2fa1178cf61fb44f1dfbf0595b2d186ddafd46f50 |
| search.py | src/pem/search.py | 73eddf84614b7f5555a529282d601f3148cfa6af24214dc7b6d614076a575b38 |
| screen.py | src/pem/screen.py | bd514384cf40c87bd81e66b104db3498cff6b754ce600c340e59203d053f0653 |
| review.py | src/pem/review.py | e3932422235b2bd12c38213421cdc74ba0af80edcfd7d25946473288c3658d71 |
| fulltext.py | src/pem/fulltext.py | 7f8907e4dddbe176a108f045929385ce3f4e7624c2723a0540c921b45996e147 |
| check.py | src/pem/check.py | 2dd617aa169fbdff10a51de3467e54c561eeba00979bbcdf53cea8a1d11c9464 |

Changes after copying: `fetch.pubmed_count` added (count-only esearch). Tests ported from tests/test_{fetch,search,screen,fulltext,check,reconcile}.py; four study-27-specific tests dropped (three read study 27 prompt files, one reads study 27's search YAML); study 32 equivalents are written with the Phase 2 prompts.
