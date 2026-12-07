"""Lookup of the gate power table: never overstates the power."""

import pytest

from oq_tools.validation import power

CSV = """# commit abc
# seed 2026
years,sharpe,n_sims,n3,n20,n1000
5,0.5,100,0.10,0.05,0.01
5,1.0,100,0.40,0.30,0.10
20,0.5,100,0.50,0.35,0.20
20,1.0,100,0.95,0.90,0.80
"""


@pytest.fixture
def table(tmp_path):
    p = tmp_path / "power.csv"
    p.write_text(CSV)
    return p


def test_picks_the_conservative_cell(table):
    got = power.p_pass(years=19.9, sharpe=0.99, trials=4, table=table)
    assert got == {"p_pass": 0.05, "years": 5.0, "sharpe": 0.5, "trials": 20, "n_sims": 100}
    assert power.p_pass(years=40, sharpe=1.5, trials=3, table=table)["p_pass"] == 0.95


@pytest.mark.parametrize("kw", [dict(years=4, sharpe=1, trials=3), dict(years=20, sharpe=0.3, trials=3),
                                dict(years=20, sharpe=1, trials=5000)])
def test_outside_the_table_has_no_power(table, kw):
    assert power.p_pass(**kw, table=table) == {"p_pass": 0.0, **kw, "n_sims": 0}


def test_default_table_path():
    assert power.TABLE.name == "gate_power.csv" and power.TABLE.parent.name == "validation"
