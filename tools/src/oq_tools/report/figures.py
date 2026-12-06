"""Figure theme where every series differs in line style or marker, so no reading depends on color alone."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path

LINESTYLES = ("-", "--", "-.", ":")
MARKERS = ("", "o", "s", "^", "D")
RC = {"font.size": 10, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
      "axes.spines.right": False, "figure.figsize": (8, 4.5), "legend.frameon": False}


def styles(n: int) -> list[dict]:
    """`n` plot keyword sets (`color`, `linestyle`, `marker`); every pair differs in line style or marker."""
    import matplotlib

    limit = len(LINESTYLES) * len(MARKERS)
    if n > limit:
        raise ValueError(f"styles() tells at most {limit} series apart; split the figure")
    colors = matplotlib.colormaps["tab10"].colors
    return [{"color": colors[i % len(colors)], "linestyle": LINESTYLES[i % len(LINESTYLES)],
             "marker": MARKERS[i // len(LINESTYLES)], "markevery": 0.1} for i in range(n)]


@contextlib.contextmanager
def theme() -> Iterator[None]:
    """The report look for every figure drawn inside the block."""
    import matplotlib

    matplotlib.use("Agg")
    with matplotlib.rc_context(RC):
        yield


def save(fig, path: Path) -> Path:
    """Writes `fig` as a 150 dpi PNG (creating the folder) and closes it."""
    import matplotlib.pyplot as plt

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path
