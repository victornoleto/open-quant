import pytest

import snapshot
from open_quant_tools.features.tactical_dca import run


def test_tactical_dca_unsupported_raises():
    body = snapshot.request("tactical_dca/presets")
    body["strategies"][0]["max_wait_days"] = 30
    with pytest.raises(NotImplementedError):
        run(body)
