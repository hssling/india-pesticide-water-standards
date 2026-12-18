"""Phase 2, step 23: Fig. 1 (studies by State beside water-source and pesticide-use ranks), Fig. 2 (top 30 registered
families by tonnage against the studies that tested them) and Fig. S1 (PRISMA 2020 flow), from outputs/lit/ (study 32,
plan v0.2). Style and formats as v1's src/07_figures.py: PNG 600 dpi, TIFF 1200 dpi LZW, EPS.

Run: PYTHONPATH=src C:/Python314/python.exe src/23_figures.py

Fig. 1 is descriptive only: no fitted line, no correlation. Every State/UT is shown, with or without a study. Ranks are 1 =
highest share of households relying on groundwater / not treating water / highest 2024-25 pesticide use; a State DPPQS
does not report shows NR, Sikkim "Organic", and J&K's 2024-25 rank is marked doubtful (Table note).
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pws.lit.summarise import ERAS  # noqa: E402

BLUE, ORANGE, LIGHT_BLUE, GREY, INK = "#2a78d6", "#c8641e", "#b9d3f2", "#6b6b6b", "#191919"
os.environ.setdefault("SOURCE_DATE_EPOCH", "1796947200")
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "ps.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False})
RANK_COLS = [("groundwater_main_source_pct_rank", "Ground-\nwater\nreliance"),
             ("no_treatment_pct_rank", "Water not\ntreated"), ("t_2024_25_rank", "Pesticide\nuse\n2024-25")]


def save(fig, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{name}.png", dpi=600, bbox_inches="tight")
    fig.savefig(folder / f"{name}.tif", dpi=1200, bbox_inches="tight", pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(folder / f"{name}.eps", bbox_inches="tight")
    plt.close(fig)


def fig1_data(root=ROOT) -> pd.DataFrame:
    d = pd.read_csv(Path(root) / "outputs/lit/context_states.csv", keep_default_na=False, na_values=[""])
    d["dppqs_note"] = d["dppqs_note"].fillna("")
    return d.sort_values(["studies", "studies_with_detection", "state"], ascending=[False, False, True]).reset_index(drop=True)


def fig2_data(root=ROOT) -> pd.DataFrame:
    d = pd.read_csv(Path(root) / "outputs/lit/table3.csv", keep_default_na=False)
    d["named"] = d["census_state"] == "named_is10500"
    for col in ("studies_total", *(f"studies_{e}" for e in ERAS)):
        d[col] = pd.to_numeric(d[col]).astype(int)
    return d


def _rank_label(value, note, state, col):
    if col == "t_2024_25_rank" and state == "Jammu & Kashmir" and pd.notna(value):
        return f"{int(value)}?"
    if pd.isna(value):
        return "Organic" if note == "Organic State" else "NR"
    return str(int(value))


def fig1(root):
    d = fig1_data(root)
    n = len(d)
    fig, (ax, tab) = plt.subplots(1, 2, figsize=(6.6, 0.155 * n + 1.1), gridspec_kw={"width_ratios": [2.3, 1.5]},
                                  sharey=True)
    y = list(range(n))[::-1]
    ax.barh(y, d["studies"], height=0.68, color=LIGHT_BLUE, label="Studies")
    ax.barh(y, d["studies_with_detection"], height=0.36, color=BLUE, label="Studies with a pesticide detected")
    top = max(int(d["studies"].max()), 1)
    for yi, s in zip(y, d["studies"]):
        ax.text(s + top * 0.015, yi, str(int(s)), va="center", fontsize=6, color=GREY if s == 0 else INK)
    ax.set_yticks(y, d["state"], fontsize=6.5)
    ax.set_xlim(0, top * 1.15)
    ax.set_xlabel("Number of studies")
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylim(-0.7, n - 0.3)
    ax.legend(frameon=False, fontsize=6.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    for j, (col, label) in enumerate(RANK_COLS):
        for yi, (_, r) in zip(y, d.iterrows()):
            value = r[col]
            shade = "#f2f2f2" if pd.isna(value) else plt.cm.Greys(0.12 + 0.5 * (1 - (value - 1) / 35))
            tab.add_patch(plt.Rectangle((j + 0.04, yi - 0.42), 0.92, 0.84, color=shade, lw=0))
            light = pd.notna(value) and value <= 12
            tab.text(j + 0.5, yi, _rank_label(value, r["dppqs_note"], r["state"], col), ha="center", va="center",
                     fontsize=5.8, color="white" if light else INK)
        tab.text(j + 0.5, n - 0.1, label, ha="center", va="bottom", fontsize=6.3)
    tab.set_xlim(0, len(RANK_COLS))
    tab.axis("off")
    fig.text(0.01, -0.01, "Ranks among 36 States/UTs (1 = highest). NFHS-5 2019-21 households; DPPQS 2024-25 consumption. "
             "NR = not reported; ? = reported value doubtful.\nA result pooled over several States counts as a study in each "
             "State but not as a detection in any one (Arunachal Pradesh, Assam, Bihar, Uttar Pradesh, Delhi).",
             fontsize=5.8, color=GREY, va="top")
    fig.tight_layout(w_pad=0.6)
    save(fig, Path(root) / "outputs/lit/figures", "Fig1_states")


def display_name(family: str) -> str:
    """Census keys are lower case; restore the capitals chemical names carry (2,4-D, MCPA)."""
    return {"2,4-d": "2,4-D", "mcpa": "MCPA", "ddt": "DDT", "hch": "HCH", "ddvp": "DDVP"}.get(family, family)


def fig2(root):
    d = fig2_data(root).iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.2, 0.17 * len(d) + 1.0))
    y = list(range(len(d)))
    early, late = d[f"studies_{ERAS[0]}"], d[f"studies_{ERAS[1]}"]
    ax.barh(y, early, height=0.62, color=BLUE, label=f"Sampled {ERAS[0]}")
    ax.barh(y, late, left=early, height=0.62, color=ORANGE, label="Sampled 2015 onwards", edgecolor="white", lw=1)
    top = max(int(d["studies_total"].max()), 1)
    for yi, total in zip(y, d["studies_total"]):
        ax.text(total + top * 0.015, yi, str(total), va="center", fontsize=6, color=GREY if total == 0 else INK)
    labels = [f"{r['rank']}. {display_name(r['family'])}{' †' if r['named'] else ''}" for _, r in d.iterrows()]
    ax.set_yticks(y, labels, fontsize=6.5)
    ax.set_xlim(0, top * 1.15)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.set_xlabel("Studies that measured the pesticide")
    ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.set_ylim(-0.7, len(d) - 0.3)
    ax.legend(frameon=False, fontsize=6.5, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    fig.text(0.01, -0.01, "Ranked by 2024-25 tonnage (DPPQS, lower bound). † = named limit in IS 10500. "
             "A study counts once per pesticide.", fontsize=5.8, color=GREY)
    fig.tight_layout()
    save(fig, Path(root) / "outputs/lit/figures", "Fig2_tested_vs_tonnage")


NICE = {"not_india": "not India", "no_water_matrix": "no water sampled", "no_field_samples": "no field samples",
        "modelling_only": "modelling only", "review": "review", "no_pesticide_measured": "no pesticide measured",
        "no_quantitative_result": "no quantitative result", "no_sampling_year_or_place": "no sampling year or place",
        "before_2000": "sampled before 2000", "not_english": "not in English",
        "duplicate_population": "same samples as another study", "full_text_not_retrieved": "full text not retrieved",
        "duplicate_text": "duplicate record"}


def _box(ax, x, y, w, h, text):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012", fc="white", ec=INK, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.3, linespacing=1.25)


def _arrow(ax, x0, y0, x1, y1):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops={"arrowstyle": "-|>", "lw": 0.7, "color": INK, "mutation_scale": 7})


def _reasons(n, prefix, skip=()):
    lines = [f"{NICE.get(s[len(prefix):], s[len(prefix):])}: {v}" for s, v in n.items()
             if s.startswith(prefix) and v > 0 and s[len(prefix):] not in skip]
    return "\n".join(lines) or "none"


def figs1(root):
    p = pd.read_csv(Path(root) / "outputs/lit/prisma.csv", keep_default_na=False)
    n = p.set_index("stage")["n"].astype(int)
    ex_ta = _reasons(n, "excluded_ta_")
    ex_ft = _reasons(n, "excluded_ft_", skip=("full_text_not_retrieved",))   # shown once, as "Not retrieved"
    n_ta = int(n[[k for k in n.index if k.startswith("excluded_ta_")]].sum())
    steps = [
        (f"Records identified\nPubMed {n['identified_pubmed']}; Europe PMC {n['identified_europepmc']}\n"
         f"Agency reports {n['identified_reports']}; reference chasing {n['identified_chasing']}", None),
        (f"Records screened (title and abstract,\ntwo readers): {n['screened']}\n"
         f"(database records after de-duplication: {n['after_dedupe']})",
         f"Excluded: {n_ta}\n{ex_ta}\nReviews used only for reference chasing: {n['reviews_for_chasing']}"),
        (f"Sought for full text: {n['sought_full_text']}\n({n['sought_full_text'] - n['identified_reports']} from screening "
         f"+ {n['identified_reports']} agency reports,\nwhich enter at full text; retracted, removed: {n['retracted']})",
         f"Not retrieved: {n['not_retrieved']}"),
        (f"Full texts assessed for eligibility: {n['assessed']}", f"Excluded:\n{ex_ft}"),
        (f"Studies included: {n['included_studies']}\nResult rows (State x pesticide x water type): "
         f"{n['included_rows']}", None),
    ]
    line, pad, gap = 0.16, 0.22, 0.30            # inches per text line, box padding, gap between rows
    tall = [max(a.count("\n") + 1, (b.count("\n") + 1) if b else 0) * line + pad for a, b in steps]
    height = sum(tall) + gap * (len(steps) - 1) + 0.2
    fig, ax = plt.subplots(figsize=(6.4, height))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, height)
    ax.axis("off")
    L, W, R, RW = 0.03, 0.46, 0.55, 0.43
    top = height - 0.1
    centres = []
    for (left, right), h in zip(steps, tall):
        lh = (left.count("\n") + 1) * line + pad
        cy = top - h / 2
        _box(ax, L, cy - lh / 2, W, lh, left)
        if right:
            rh = (right.count("\n") + 1) * line + pad
            _box(ax, R, cy - rh / 2, RW, rh, right)
            _arrow(ax, L + W, cy, R, cy)
        centres.append((cy, lh))
        top -= h + gap
    for (cy, lh), (ny, nh) in zip(centres, centres[1:]):
        _arrow(ax, L + W / 2, cy - lh / 2, L + W / 2, ny + nh / 2)
    save(fig, Path(root) / "outputs/lit/figures", "FigS1_prisma")


def main(argv=None, root=ROOT):
    root = Path(root)
    fig1(root)
    fig2(root)
    figs1(root)
    print(f"Figures written to {root / 'outputs/lit/figures'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
