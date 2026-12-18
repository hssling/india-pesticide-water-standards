"""The agency-report hand search (plan v0.2; DEV-5): CGWB and CPCB reports, digital PDFs that report pesticide results only.

The controller saves each candidate report under data_raw/lit/reports/<slug>.pdf and lists it in
data/lit/search/agency_reports.csv (key, source, title, year, url). `assess` then decides by code: no file is
`not_retrieved`; a PDF without a text layer on at least 80% of its pages is `not_digital` (no OCR); a PDF whose text names
no term of the registered pesticide list is `no_pesticide_results`; the rest go to the two full-text readers (`full_text`).
"""
import hashlib
import re
from pathlib import Path

import pandas as pd
import yaml

REPORT_COLUMNS = ("key", "source", "title", "year", "url", "sha256", "pages", "text_pages", "pesticide_terms_found",
                  "decision", "note")
DECISIONS = ("full_text", "not_digital", "no_pesticide_results", "not_retrieved")


def has_text_layer(pdf_bytes: bytes, min_chars: int = 200, min_share: float = 0.8) -> tuple[int, int, bool]:
    """(pages, pages with at least min_chars characters of text, whether that share is at least min_share)."""
    import fitz
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        lengths = [len(page.get_text().strip()) for page in doc]
    pages = len(lengths)
    text_pages = sum(n >= min_chars for n in lengths)
    return pages, text_pages, pages > 0 and text_pages / pages >= min_share


def _terms(yaml_path) -> list[str]:
    return list(yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))["pesticides"])


def pesticide_terms(text: str, yaml_path) -> list[str]:
    """The registered `pesticides` terms found in text: case-insensitive, word-bounded; a trailing * is a prefix."""
    found = []
    for term in _terms(yaml_path):
        stem = term.rstrip("*")
        tail = r"\w*" if term.endswith("*") else ""
        if re.search(rf"(?<![\w-]){re.escape(stem)}{tail}(?![\w-])", text, re.I):
            found.append(term)
    return found


def validate_register(df: pd.DataFrame) -> None:
    missing = [c for c in REPORT_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"the register lacks the column(s) {missing}")
    keys = df["key"].astype(str)
    if keys.duplicated().any():
        raise ValueError(f"duplicate key(s): {sorted(set(keys[keys.duplicated()]))}")
    bad_keys = [k for k in keys if not k.startswith("report:")]
    if bad_keys:
        raise ValueError(f"every key starts with 'report:', not {bad_keys[:3]}")
    bad = df.loc[~df["decision"].isin(DECISIONS), "key"].tolist()
    if bad:
        raise ValueError(f"decision must be one of {DECISIONS}: {bad[:3]}")
    blank = df["sha256"].fillna("").astype(str).str.strip().eq("")
    no_hash = df.loc[df["decision"].eq("full_text") & blank, "key"].tolist()
    if no_hash:
        raise ValueError(f"a full_text report needs its sha256: {no_hash[:3]}")


def assess(register: pd.DataFrame, pdf_dir, yaml_path) -> pd.DataFrame:
    """Fill sha256, pages, text_pages, pesticide_terms_found and decision for each listed report, by code."""
    out = register.copy()
    for col in REPORT_COLUMNS:
        if col not in out.columns:
            out[col] = ""
    out = out.astype({c: object for c in REPORT_COLUMNS})
    for i, row in out.iterrows():
        path = Path(pdf_dir) / f"{row['key'].removeprefix('report:')}.pdf"
        if not path.exists():
            out.loc[i, ["sha256", "pages", "text_pages", "pesticide_terms_found", "decision"]] = \
                ["", "", "", "", "not_retrieved"]
            continue
        data = path.read_bytes()
        if not data.lstrip().startswith(b"%PDF"):
            out.loc[i, ["sha256", "pages", "text_pages", "pesticide_terms_found", "decision"]] = \
                ["", "", "", "", "not_retrieved"]
            out.loc[i, "note"] = (str(out.loc[i, "note"]) + " the address served a file that is not a PDF").strip()
            continue
        pages, text_pages, digital = has_text_layer(data)
        out.loc[i, "sha256"] = hashlib.sha256(data).hexdigest()
        out.loc[i, ["pages", "text_pages"]] = [str(pages), str(text_pages)]
        if not digital:
            out.loc[i, ["pesticide_terms_found", "decision"]] = ["", "not_digital"]
            continue
        import fitz
        with fitz.open(stream=data, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
        terms = pesticide_terms(text, yaml_path)
        out.loc[i, "pesticide_terms_found"] = ";".join(terms)
        out.loc[i, "decision"] = "full_text" if terms else "no_pesticide_results"
    return out[list(REPORT_COLUMNS)]
