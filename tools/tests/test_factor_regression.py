import numpy as np
import pytest

from open_quant_tools.features import factor_regression as fr




def test_distributions():
    assert fr.t_ppf(0.975, 10) == pytest.approx(2.2281388519649385, rel=1e-10)
    assert fr.chi2_sf(3.841458820694124, 1) == pytest.approx(0.05, rel=1e-10)
    assert fr.f_sf(4.964602743730711, 1, 10) == pytest.approx(0.05, rel=1e-10)
    assert fr.t_sf(1.0, 1) == pytest.approx(0.25, rel=1e-12)  # Cauchy
    assert fr.chi2_sf(2.0, 2) == pytest.approx(np.exp(-1), rel=1e-12)


def test_not_implemented_ids():
    base = {"portfolio": {"allocation": {"SPYSIM": 100}}, "frequency": "MONTHLY", "rf_source": "TBILL",
            "preset_factors": ["TERM_LONG"], "custom_factors": []}
    for over in ({"preset_factors": ["FF5RMW"]}, {"rf_source": "AQRRF"}, {"target_currency": "BRL"},
                 {"preset_factors": ["CREDIT"]}):
        with pytest.raises(NotImplementedError):
            fr.run({**base, **over})
