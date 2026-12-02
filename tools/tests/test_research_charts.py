
import pytest

from open_quant_tools.features import research_charts as rc



def _study(**over):
    m = {"id": "a", "label": "a", "ticker": "SPY", "source": "market", "metric": "return", "unit": "percent",
         "basis": "total", "timing": "concurrent", "window": 1, "window_unit": "months"}
    b = {"observation": "date", "universe": ["SPY"], "start_date": "2016-01-01", "end_date": "2016-12-31",
         "target_currency": "USD", "sampling": "Monthly", "offset": 0, "measures": [m], "conditions": [],
         "event": None, "parity": "independent", "summaries": {"fit": "none"}}
    return {**b, **over}


@pytest.mark.parametrize("over,why", [
    ({"parity": "signal"}, "delegated"),
    ({"parity": "dual"}, "delegated"),
    ({"target_currency": "BRL"}, "currency"),
    ({"observation": "company"}, "no local source"),
    ({"observation": "fiscal_period"}, "no local source"),
])
def test_research_charts_not_implemented(over, why):
    with pytest.raises(NotImplementedError, match=why):
        rc.run(_study(**over))


@pytest.mark.parametrize("source", ["issuer", "synthetic"])
def test_research_charts_not_implemented_sources(source):
    b = _study()
    b["measures"][0]["source"] = source
    with pytest.raises(NotImplementedError, match="no local source"):
        rc.run(b)


def test_research_charts_invalid():
    with pytest.raises(ValueError, match="sampling"):
        rc.run(_study(sampling="Hourly"))
    with pytest.raises(ValueError, match="duplicate"):
        b = _study()
        b["measures"].append(dict(b["measures"][0]))
        rc.run(b)
    with pytest.raises(ValueError, match="event"):
        rc.run(_study(observation="event"))
