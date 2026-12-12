"""Fig. 1 consumption by coverage state (range); Fig. 2 limits for the 18 named rows. Run: PYTHONPATH=src python src/07_figures.py"""
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from pws.figs import fig1_data, fig2_data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
BLUE, ORANGE, TEAL, PURPLE, GREY = "#2a78d6", "#c8641e", "#1b8a6b", "#8a5db0", "#6b6b6b"
os.environ.setdefault("SOURCE_DATE_EPOCH", "1796947200")
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "ps.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
LAB = {"is10500_named": "Named limit in IS 10500", "who_assessed_any": "Assessed by WHO (any state)", "gap_neither": "Neither named nor assessed"}
COL = {"is10500_named": BLUE, "who_assessed_any": TEAL, "gap_neither": ORANGE}


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=600, bbox_inches="tight")
    fig.savefig(FIG / f"{name}.tif", dpi=1200, bbox_inches="tight", pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(FIG / f"{name}.eps", bbox_inches="tight")
    plt.close(fig)


def fig1():
    s = pd.read_csv(OUT / "consumption_share.csv")
    d = fig1_data(s)
    years = sorted(s["year"].unique())
    x = list(range(len(years)))
    n = len(x) - 1
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    for state, g in d.items():
        g = g.set_index("year").reindex(years)
        c = COL[state]
        ax.fill_between(x[:n], g["lower_pct"][:n], g["upper_pct"][:n], color=c, alpha=0.22, lw=0)
        ax.plot(x[:n], g["lower_pct"][:n], color=c, lw=1.8, marker="o", ms=3.2, label=LAB[state])
        ax.plot(x[:n], g["upper_pct"][:n], color=c, lw=0.9, marker="o", ms=3.2, mfc="white")
        ax.plot(x[n - 1:], g["upper_pct"][n - 1:], color=c, lw=0.8, ls=(0, (3, 2)))
        ax.plot([x[n]], g["upper_pct"][n:], marker="o", ms=3.2, color=c, mfc="white", ls="none")
    t = s[s["state"] == "gap_neither"].set_index("year").reindex(years)
    ax.plot(x[:n], 100 * t["unmatched_t"][:n] / t["total_chemical_t"][:n], color=GREY, lw=1, marker="s", ms=3, label="Rows with an unidentified name")
    ax.plot(x[:n], 100 * t["unregistered_t"][:n] / t["total_chemical_t"][:n], color=PURPLE, lw=1, marker="^", ms=3, label="Actives not on the registered list")
    ax.set_xticks(x, [y[2:] for y in years], rotation=45)
    ax.set_ylabel("% of chemical-pesticide tonnage")
    ax.set_ylim(0, 80)
    ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.annotate("2025-26 provisional", (x[n], 5), fontsize=6.5, ha="right", color=GREY)
    ax.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, 1.27), ncol=2)
    fig.tight_layout()
    save(fig, "Fig1_shares")


def fig2():
    d = fig2_data(pd.read_csv(OUT / "table3.csv", keep_default_na=False)).iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    y = list(range(len(d)))
    ax.hlines(y, d[["is10500_ug_l", "is14543_ug_l"]].min(axis=1), d[["is10500_ug_l", "is14543_ug_l"]].max(axis=1), color="#cfcfcf", lw=1)
    ax.scatter(d["is10500_ug_l"], y, color=BLUE, s=18, zorder=3, label="IS 10500 (tap water)")
    ax.scatter(d["is14543_ug_l"], y, color=ORANGE, marker="s", s=16, zorder=3, label="IS 14543 (packaged water, Annex D)")
    ax.scatter(d["who_gv_ug_l"], y, color=TEAL, marker="D", s=18, zorder=4, label="WHO guideline value")
    ax.scatter(d["who_hbv_ug_l"], y, facecolors="white", edgecolors=TEAL, marker="D", s=18, zorder=4, label="WHO health-based value (no guideline value)")
    ax.set_xscale("log")
    ax.set_yticks(y, [f"{p}{' *' if s == 'banned' else ''}" for p, s in zip(d["pesticide"], d["indian_status"])])
    ax.set_xlabel("Limit, µg/L (log scale)")
    ax.grid(axis="x", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2)
    fig.text(0.01, 0.005, "* banned in India", fontsize=6.5, color=GREY)
    fig.tight_layout()
    save(fig, "Fig2_limits")


if __name__ == "__main__":
    fig1()
    fig2()
