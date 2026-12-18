"""Phase 2 Task 14: Figures 1, 2 and S1 from the Task 13 outputs."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def analysed(tmp):
    load(ROOT / "tests" / "lit" / "test_analysis.py", "ta13").setup(tmp)
    return load(ROOT / "src" / "23_figures.py", "fig23")


def test_figures_written(tmp_path):
    m = analysed(tmp_path)
    m.main([], root=tmp_path)
    out = tmp_path / "outputs/lit/figures"
    for name in ("Fig1_states", "Fig2_tested_vs_tonnage", "FigS1_prisma"):
        for ext in ("png", "tif", "eps"):
            assert (out / f"{name}.{ext}").stat().st_size > 1000, f"{name}.{ext}"


def test_fig2_shows_zero(tmp_path):
    d = analysed(tmp_path).fig2_data(tmp_path)
    assert len(d) == 30 and (d["studies_total"] == 0).any()
    assert {"studies_2000-2014", "studies_2015-", "named"} <= set(d.columns)


def test_fig1_keeps_states_without_study(tmp_path):
    d = analysed(tmp_path).fig1_data(tmp_path)
    assert len(d) == 36 and (d["studies"] == 0).sum() == 33
