
import numpy as np

from open_quant_tools.features import montecarlo as mc


def test_without_replacement_never_repeats_history():
    body = {"simulations": 30, "min_block_length_years": 1.0, "max_block_length_years": 3.0,
            "block_sampling_method": "WITHOUT_REPLACEMENT"}
    idx = mc.draw(np.random.default_rng(1), 9000, 20 * 252, body)
    assert all(len(np.unique(row)) == len(row) for row in idx)
