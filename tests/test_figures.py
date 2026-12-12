from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from pws.figs import fig1_data, fig2_data

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def _need():
    if not (OUT / "consumption_share.csv").exists() or not (OUT / "table3.csv").exists():
        pytest.skip("run the runners first")


def test_fig1_data_equal_the_csv_cells():
    _need()
    s = pd.read_csv(OUT / "consumption_share.csv")
    d = fig1_data(s)
    for state, g in d.items():
        for year, lo, up in zip(g["year"], g["lower_pct"], g["upper_pct"]):
            r = s[(s["state"] == state) & (s["year"] == year)].iloc[0]
            assert (lo, up) == (r["lower_pct"], r["upper_pct"])
    assert set(d) == {"is10500_named", "who_assessed_any", "gap_neither"}


def test_fig2_data_equal_the_csv_cells_and_use_a_log_axis_safe_values():
    _need()
    t = pd.read_csv(OUT / "table3.csv", keep_default_na=False)
    d = fig2_data(t)
    assert len(d) == 18 and (d["is10500_ug_l"] > 0).all()
    for _, r in d.iterrows():
        row = t[t["pesticide"] == r["pesticide"]].iloc[0]
        assert r["is10500_ug_l"] == float(row["is10500_ug_l"])
        assert (r["who_gv_ug_l"] == float(row["who_gv_ug_l"])) if row["who_gv_ug_l"] != "" else pd.isna(r["who_gv_ug_l"])


def test_figures_are_1200_dpi_tiff_within_6_75_inches():
    Image.MAX_IMAGE_PIXELS = None
    for name in ("Fig1_shares", "Fig2_limits"):
        base = OUT / "figures" / name
        if not base.with_suffix(".tif").exists():
            pytest.skip("run src/07_figures.py first")
        im = Image.open(base.with_suffix(".tif"))
        assert round(im.info["dpi"][0]) == 1200 and im.size[0] / 1200 <= 6.75
        assert base.with_suffix(".eps").exists() and base.with_suffix(".png").exists()
