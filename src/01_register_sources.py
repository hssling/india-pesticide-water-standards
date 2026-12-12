"""Copy study 24 and 30 inputs from their tags, write data/source_register.csv and the two MANIFEST.csv files.

Run: python src/01_register_sources.py. Source documents stay in data_raw/ (git-ignored). The BIS PDFs carry the downloader's
account details in every footer and must never be committed or redistributed.
"""
import csv
import subprocess
from pathlib import Path

from pws.sources import sha256_file

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT.parent
FIELDS = ["source_id", "title", "url", "file", "sha256", "accessed", "status", "note"]
TODAY = "2026-12-12"
BIS_NOTE = "footers carry the downloader's account details; never redistribute; transcribed tables only"
COPIES = {
    "study24": (CODE / "india-pesticide-label-mrl-census", "v1.0.2", "data",
                ["registered_pesticides.csv", "banned_pesticides.csv", "pesticide_synonyms.csv"]),
    "study24o": (CODE / "india-pesticide-label-mrl-census", "v1.0.2", "outputs", ["census_pairs.csv"]),
    "study30": (CODE / "india-highly-hazardous-pesticides", "v1.0.0", "outputs", ["classification.csv", "universe.csv"]),
}
DOCS = [
    ("is10500_2012", "IS 10500:2012 Drinking Water - Specification (Second Revision), reaffirmed 2023, with Amendments 1 to 4",
     "https://standards.bis.gov.in/", "data_raw/10500_2012_reaff2023_amd4.pdf", BIS_NOTE),
    ("is10500_2012_original", "IS 10500:2012 Drinking Water - Specification (as first published; no amendments)",
     "https://standards.bis.gov.in/", "data_raw/is.10500.2012.pdf", BIS_NOTE),
    ("is14543_2024", "IS 14543:2024 Packaged Drinking Water (other than Packaged Natural Mineral Water) - Specification (Third Revision)",
     "https://standards.bis.gov.in/", "data_raw/14543_2024.pdf", BIS_NOTE),
    ("fssai_ch210", "FSSAI Food Product Standards, chapter 2.10 Beverages (other than dairy and fruit and vegetable based), Version 2 (4 Nov 2024)",
     "https://fssai.gov.in/", "data_raw/Chapter 2_10_BEVERAGES_Other than Dairy and Fruits  Vegetables based.pdf", ""),
    ("fssai_scheme_2025", "FSSAI scheme of testing for packaged drinking water and mineral water, letter RCD-15001/19/2025-Regulatory of 17 Dec 2025",
     "https://fssai.gov.in/", "data_raw/6944f19f64122Scheme of Testing PDW MW.pdf", ""),
    ("who_gdwq4_3add_chemical", "WHO Guidelines for drinking-water quality, 4th edition incorporating the first, second and third addenda: chapter 8 Chemical aspects",
     "https://cdn.who.int/media/docs/default-source/wash-documents/water-safety-and-quality/dwq-guidelines-4/gdwq_4ed_with_third-addenda_chemical-aspects.pdf",
     "data_raw/who_gdwq4_3add_chemical_aspects.pdf", ""),
    ("who_gdwq4_3add_annex3", "WHO Guidelines for drinking-water quality, 4th edition with addenda 1 to 3: Annex 3 Chemical summary tables",
     "https://cdn.who.int/media/docs/default-source/wash-documents/water-safety-and-quality/dwq-guidelines-4/gdwq_4ed_with_third-addenda_ann-3-chemical-summary-tables.pdf",
     "data_raw/who_gdwq4_3add_annex3_summary_tables.pdf", ""),
    ("who_gdwq4_3add_full", "WHO Guidelines for drinking-water quality, 4th edition with addenda 1 to 3 (full document, 647 pages)",
     "https://iris.who.int/server/api/core/bitstreams/c60cc28e-defe-45ed-b157-71fdd43902bf/content", "data_raw/who_gdwq4_3add_full.pdf", ""),
    ("dppqs_use", "DPPQS pesticide-wise consumption of indigenous pesticides, 2021-22 to 2025-26",
     "https://ppqs.gov.in/sites/default/files/10_pesticide-wise_consumption_of_indigenuous_pesticides_0.xlsx",
     "data_raw/dppqs_pesticidewise_consumption_2021-26.xlsx", "2025-26 provisional"),
]


def main():
    rows = []
    for source_id, title, url, file, note in DOCS:
        rows.append(dict(zip(FIELDS, [source_id, title, url, file, sha256_file(ROOT / file), TODAY, "archived", note])))
    with open(ROOT / "data" / "source_register.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    manifests = {"study24": [], "study30": []}
    for key, (repo, tag, folder, names) in COPIES.items():
        target = "study24" if key.startswith("study24") else "study30"
        out = ROOT / "data" / target
        out.mkdir(exist_ok=True)
        for name in names:
            blob = subprocess.run(["git", "-C", str(repo), "show", f"{tag}:{folder}/{name}"], capture_output=True,
                                  check=True).stdout.replace(b"\r\n", b"\n")
            (out / name).write_bytes(blob)
            manifests[target].append((name, tag))
    for target, items in manifests.items():
        with open(ROOT / "data" / target / "MANIFEST.csv", "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["file", "sha256", "tag"])
            for name, tag in items:
                w.writerow([name, sha256_file(ROOT / "data" / target / name), tag])
    print(len(rows), "sources")


if __name__ == "__main__":
    main()
