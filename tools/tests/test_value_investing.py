import pytest




# --- edge inputs ---


def test_statement_fallbacks():
    from open_quant_tools.features import value_investing as vi

    assert vi._resolve_fcf({"freeCashFlow": 5}) == (5, "reported")
    assert vi._resolve_fcf({"ncfo": 10, "capex": -3}) == (7, "calculated")
    assert vi._resolve_fcf({"ncfo": 10}) == (None, "unavailable")
    assert vi._debt({"debt": 4}) == 4 and vi._debt({"debtCurrent": 1, "debtNonCurrent": 2}) == 3
    assert vi._debt({"debtCurrent": 1}) is None and vi._capital({"equity": 1, "cashAndEq": 1}) is None
    assert vi._net_debt({"debt": 4, "cashAndEq": 1}) == 3 and vi._net_debt({"debt": 4}) is None
    assert vi._bisect(lambda x: x - 5, 0, 1) is None and vi._bisect(lambda x: x - 0.5, 0, 1) == pytest.approx(0.5)


def test_derived_metrics_without_capital_or_working_capital_stay_empty():
    from open_quant_tools.features import value_investing as vi

    v = {"revenue": 100.0, "netinc": 10.0, "totalAssets": 200.0, "equity": 80.0}
    d = vi._derived(v, "annual", {"totalAssets": 180.0, "equity": 70.0}, None, 0.21, 0.08)
    assert d["roic_proxy"] is None and d["roic_spread"] is None and d["cash_cycle_days"] is None
    assert d["receivable_days"] is None and d["roa_calc"] is not None and d["roe_calc"] is not None




def test_projection_texts_are_optional(monkeypatch, tmp_path):
    """Metric definitions and notes come from an optional file beside the market database."""
    from open_quant_tools import store
    from open_quant_tools.features import value_investing

    monkeypatch.setattr(store, "DB", tmp_path / "market.sqlite")
    assert value_investing._texts() == {"metrics": [], "notes": []}
    (tmp_path / "value_investing_texts.json").write_text('{"metrics": [{"id": "roic"}], "notes": ["n"]}')
    assert value_investing._texts() == {"metrics": [{"id": "roic"}], "notes": ["n"]}
