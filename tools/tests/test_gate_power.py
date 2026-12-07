"""The power simulator drives the real gates: a dominant edge passes, no edge fails, the table keeps provenance."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from oq_tools.validation import power

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))  # workers re-import it by name
import gate_power as gp  # noqa: E402


def test_study_shape_and_edge():
    s = gp.make_study(1.0, 10, np.random.default_rng(0))
    assert s.shape == (2520, 20) and list(s.columns[:2]) == ["c00", "c01"]
    corr = np.corrcoef(s.to_numpy().T)[0, 1:]
    assert 0.6 < corr.mean() < 0.8


def test_a_strong_edge_passes_and_no_edge_fails():
    strong = gp.gate_study(gp.make_study(4.0, 10, np.random.default_rng(1)), seed=1, resamples=300)
    assert strong["base"] is True and all(strong[f"dsr_p_{n}"] < 0.05 for n in gp.NS)
    null = gp.gate_study(gp.make_study(0.0, 10, np.random.default_rng(2)), seed=2, resamples=300)
    assert null["dsr_p_3"] > 0.05


def test_grid_aggregate_and_table(tmp_path):
    cells = [{"cell_id": 0, "years": 5, "sharpe": 0.5}, {"cell_id": 1, "years": 5, "sharpe": 4.0}]
    raw = tmp_path / "raw.parquet"
    gp.run_grid(cells, sims=2, workers=1, out=raw, resamples=200)
    agg = gp.aggregate(pd.read_parquet(raw))
    assert list(agg.columns) == ["years", "sharpe", "n_sims"] + [f"n{n}" for n in gp.NS]
    assert agg.n_sims.tolist() == [2, 2] and agg.loc[1, "n3"] == 1.0
    table = tmp_path / "power.csv"
    gp.write_table(agg, table, seed=2026, sims=2)
    assert table.read_text().startswith("# ")
    assert power.p_pass(years=5, sharpe=4.0, trials=3, table=table)["p_pass"] == 1.0


def test_cells_cover_the_axes():
    cells = gp.build_cells()
    assert len(cells) == len(gp.YEARS) * len(gp.SHARPES)
    assert {c["cell_id"] for c in cells} == set(range(len(cells)))
