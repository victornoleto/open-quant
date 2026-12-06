"""Report figures: every series is told apart by line style or marker, never by color alone."""

import matplotlib.pyplot as plt
import pytest

from oq_tools.report import figures


@pytest.mark.parametrize("n", range(1, 21))
def test_styles_never_color_only(n):
    styles = figures.styles(n)
    assert len(styles) == n
    assert len({(s["linestyle"], s["marker"]) for s in styles}) == n
    assert all(s["color"] for s in styles)


def test_styles_rejects_more_than_it_can_tell_apart():
    with pytest.raises(ValueError, match="at most"):
        figures.styles(len(figures.LINESTYLES) * len(figures.MARKERS) + 1)


def test_save_writes_png_and_closes(tmp_path):
    with figures.theme():
        fig, ax = plt.subplots()
        for s in figures.styles(3):
            ax.plot([1, 2, 3], [1, 3, 2], **s)
    out = figures.save(fig, tmp_path / "sub" / "fig.png")
    assert out.stat().st_size > 1_000
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert not plt.fignum_exists(fig.number)
