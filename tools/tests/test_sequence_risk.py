"""Sequence of Returns Risk: the block draw and the deterministic rules after it."""

import numpy as np
import pytest

from open_quant_tools import store
from open_quant_tools.features import sequence_risk as sq

pytestmark = pytest.mark.skipif(not store.DB.exists(), reason="market database not found (docs/data.md)")


@pytest.mark.parametrize("n", [252, 1260, 12600])
def test_draw_blocks_partition(n):
    """Block draw: a partition of the window (each session once), 3 to 8 blocks, none below 5% of the window."""
    rng = np.random.default_rng(0)
    for _ in range(200):
        blocks, original = sq.draw_blocks(rng, n)
        assert sq.BLOCKS[0] <= len(blocks) <= sq.BLOCKS[1]
        assert sorted(sq.block_index(blocks)) == list(range(n))
        assert min(b - a for a, b in blocks) >= n * sq.MIN_BLOCK_FRAC
        assert original == (blocks == sorted(blocks))
