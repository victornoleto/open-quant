"""Charts: one theme for every figure, identity never by color alone, PNG and offline interactive HTML."""

import shutil

import numpy as np
import pandas as pd
import pytest

from oq_tools.report import charts

IDX = pd.bdate_range("2020-01-01", periods=300)
DF = pd.DataFrame({f"s{i}": np.linspace(1, 2 + i, len(IDX)) for i in range(4)}, IDX)
chrome = pytest.mark.skipif(not (shutil.which("google-chrome") or shutil.which("chromium")),
                            reason="PNG export needs Chrome (kaleido)")


def test_palettes_have_eight_fixed_slots_and_dashes():
    assert len(charts.LIGHT) == len(charts.DARK) == len(charts.DASHES) == 8


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_theme_is_registered_and_minimal(mode):
    t = charts.theme(mode)
    assert list(t.layout.colorway) == (charts.LIGHT if mode == "light" else charts.DARK)
    assert t.layout.font.family.startswith("Inter")
    assert t.layout.xaxis.showgrid is False and t.layout.yaxis.showgrid is True
    with pytest.raises(ValueError, match="light or dark"):
        charts.theme("sepia")


def test_line_colors_solid_lines_and_one_legend_on_top():
    fig = charts.line(DF, title="T", subtitle="S", y_title="growth", x_title="date", log=True)
    lines = [t for t in fig.data if t.mode and "lines" in t.mode]
    assert [t.line.color for t in lines] == charts.LIGHT[:4]
    assert {t.line.dash for t in lines} == {"solid"}  # dashes only when asked for
    assert not fig.layout.annotations and fig.layout.showlegend  # the top legend names the lines, nothing at their ends
    assert fig.layout.xaxis.title.text == "date" and fig.layout.yaxis.title.text == "growth"
    assert fig.layout.yaxis.type == "log" and fig.layout.title.subtitle.text == "S"
    assert fig.layout.xaxis.rangeselector.buttons  # time series get a period selector


def test_percent_axis():
    wide = pd.DataFrame({f"s{i}": np.arange(3.0) for i in range(6)}, pd.bdate_range("2020-01-01", periods=3))
    fig = charts.line(wide, title="T", percent=True)
    assert fig.layout.showlegend and fig.layout.yaxis.tickformat == ".0%"


def test_non_time_index_has_no_period_selector_and_bars_can_stand():
    fig = charts.line(pd.DataFrame({"a": [1.0, 2.0]}, index=[0, 1]), title="T")
    assert not fig.layout.xaxis.rangeselector.buttons
    bars = charts.bar(pd.DataFrame({"a": [1.0, 2.0]}, index=["x", "y"]), title="B")
    assert bars.data[0].x == ("x", "y") and bars.data[0].text is None


def test_a_ninth_series_is_refused():
    with pytest.raises(ValueError, match="Other"):
        charts.line(pd.DataFrame({f"s{i}": [1.0, 2.0] for i in range(9)}), title="T")


def test_color_follows_the_name_not_the_position():
    names = ["a", "b", "c"]
    assert charts.color_for("c", names) == charts.LIGHT[2]
    assert charts.color_for("c", names, "dark") == charts.DARK[2]
    fig = charts.line(DF[["s2"]], title="T", names=list(DF.columns))
    assert fig.data[0].line.color == charts.LIGHT[2]


def test_area_is_for_drawdowns():
    dd = pd.Series(np.minimum(0, np.sin(np.arange(50))) / 10, pd.bdate_range("2020-01-01", periods=50), name="dd")
    fig = charts.area(dd, title="Drawdown")
    assert fig.data[0].fill == "tozeroy" and fig.layout.yaxis.tickformat == ".0%"
    with pytest.raises(ValueError, match="at or below zero"):
        charts.area(dd.abs(), title="x")


def test_bar_dot_heatmap_scatter():
    cat = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    bar = charts.bar(cat, title="B", orientation="h", value_format="{:.0f} s")
    assert [t.marker.color for t in bar.data] == charts.LIGHT[:2] and bar.data[0].orientation == "h"
    assert bar.data[0].text == ("1 s", "2 s")
    dot = charts.dot(cat, title="D", log=True)
    assert [t.marker.symbol for t in dot.data] == list(charts.SYMBOLS[:2]) and dot.layout.xaxis.type == "log"
    heat = charts.heatmap(cat, title="H", text=cat.map(lambda v: f"{v:.0f}x"))
    assert heat.data[0].colorscale[0][1] == charts.SEQUENTIAL[0] and heat.data[0].text[0][0] == "1x"
    div = charts.heatmap(cat - 2.5, title="H", diverging=True)
    assert div.data[0].zmid == 0 and div.data[0].colorscale[len(div.data[0].colorscale) // 2][1] == charts.NEUTRAL
    pts = pd.DataFrame({"risk": [10, 12], "ret": [5, 6], "name": ["p", "q"], "group": ["g1", "g2"]})
    sc = charts.scatter(pts, x="risk", y="ret", label="name", color="group", title="S")
    assert [t.marker.color for t in sc.data] == charts.LIGHT[:2]
    with pytest.raises(ValueError, match="3 colour groups"):
        charts.scatter(pts.assign(group=list("ab")).iloc[[0, 1, 0, 1]].assign(group=list("abcd")),
                       x="risk", y="ret", label="name", color="group", title="S")
    plain = charts.scatter(pts, x="risk", y="ret", label="name", title="S")
    assert len(plain.data) == 1


def test_html_is_offline_and_toggles_theme(tmp_path):
    out = charts.save(charts.line(DF, title="T"), tmp_path / "x" / "fig.html")
    html = out.read_text()
    assert '<script src="http' not in html and "oq-theme-toggle" in html and "prefers-color-scheme" in html


@chrome
def test_png(tmp_path):
    out = charts.save(charts.line(DF, title="T"), tmp_path / "fig.png")
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_unknown_extension(tmp_path):
    with pytest.raises(ValueError, match=".png or .html"):
        charts.save(charts.line(DF, title="T"), tmp_path / "fig.svg")


def test_axis_titles_stand_clear_of_tick_labels():
    t = charts.theme("light").layout
    assert t.yaxis.title.standoff >= 16 and t.xaxis.title.standoff >= 12


def test_log_axis_labels_minor_ticks_with_full_numbers():
    df = pd.DataFrame({"gap": [7e-12, 6e-12]}, pd.date_range("2020-01-01", periods=2))
    assert charts.line(df, title="t", log=True).layout.yaxis.tickformat == "~g"


def test_drawdowns_give_each_series_its_own_panel_over_the_benchmark():
    idx = pd.bdate_range("2020-01-01", periods=400)
    dd = pd.DataFrame({k: np.minimum(0, np.sin(np.arange(400) / (5 + i))) / (4 + i) for i, k in enumerate(["A", "B", "SPY"])}, idx)
    fig = charts.drawdowns(dd, title="T", benchmark="SPY")
    fills = [t for t in fig.data if t.fill == "tozeroy"]
    assert [t.name for t in fills] == ["A", "B"]  # one filled panel per series, the benchmark has none
    assert [t.line.color for t in fills] == charts.LIGHT[:2]
    ghosts = [t for t in fig.data if t.name == "SPY"]
    assert len(ghosts) == 2 and {t.yaxis for t in ghosts} == {"y", "y2"}  # the benchmark sits behind every panel
    assert all(t.meta["oq"] == charts.BENCHMARK and t.line.dash == "solid" for t in ghosts)
    assert len(fills[0].x) < len(idx) / 4  # weekly troughs, not daily noise
    assert fills[0].y.min() == pytest.approx(dd["A"].min())  # the trough survives the resampling
    assert fig.layout.yaxis.matches == fig.layout.yaxis2.matches or fig.layout.yaxis2.matches == "y"  # one depth scale
    labels = " ".join(a.text for a in fig.layout.annotations)
    assert "A" in labels and "B" in labels and "SPY" in labels and "%" in labels  # names and worst depth in text
    with pytest.raises(ValueError, match="at or below zero"):
        charts.drawdowns(dd.abs(), title="T")
    with pytest.raises(ValueError, match="benchmark 'x' is not a column"):
        charts.drawdowns(dd, title="T", benchmark="x")


def test_dashes_are_opt_in():
    fig = charts.line(DF, title="T", dashes=True)
    assert [t.line.dash for t in fig.data] == charts.DASHES[:4]


def test_benchmark_is_black_and_the_strategy_keeps_the_primary_blue():
    df = DF[["s3", "s0", "s1"]]
    fig = charts.line(df, title="T", benchmark="s3")
    color = {t.name: t.line.color for t in fig.data}
    assert color == {"s3": charts.BENCHMARK["light"], "s0": charts.LIGHT[0], "s1": charts.LIGHT[1]}
    bench = fig.data[0]  # drawn first, so the strategy line stays on top of it
    assert bench.name == "s3" and bench.meta["oq"] == charts.BENCHMARK  # the HTML toggle swaps it to dark-mode ink
    assert bench.legendrank > max(t.legendrank for t in fig.data[1:])  # but listed last in the legend
    with pytest.raises(ValueError, match="benchmark 'x' is not a column"):
        charts.line(df, title="T", benchmark="x")


def test_horizontal_bars_keep_labels_apart_and_room_for_values():
    neg = pd.DataFrame({"dd": [-0.396, -0.323]}, index=["a long portfolio name", "b"])
    fig = charts.bar(neg, title="B", orientation="h", value_format="{:.1%}")
    assert fig.layout.yaxis.ticklabelstandoff >= 12
    lo, hi = fig.layout.xaxis.range
    assert lo < -0.396 - 0.03 and hi == 0  # the printed value sits inside the plot, never over the labels
    pos = charts.bar(-neg, title="B", orientation="h", value_format="{:.1%}")
    assert pos.layout.xaxis.range[0] == 0 and pos.layout.xaxis.range[1] > 0.396 + 0.03
    plain = charts.bar(neg, title="B", orientation="h")
    assert plain.layout.xaxis.range is None


def test_drawdowns_past_four_series_take_two_columns_and_need_no_benchmark():
    idx = pd.date_range("2020-01-31", periods=60, freq="ME")
    dd = pd.DataFrame({f"s{i}": np.minimum(0, np.sin(np.arange(60) / (3 + i))) / 5 for i in range(5)}, idx)
    fig = charts.drawdowns(dd, title="T", freq=None)
    assert len(fig.data) == 5 and all(t.fill == "tozeroy" for t in fig.data)  # no benchmark: no black line
    assert len(fig.data[0].x) == 60  # freq=None keeps the index as it is
    assert {t.xaxis for t in fig.data} == {"x", "x2", "x3", "x4", "x5"}
    assert fig.layout.xaxis.domain[1] < 0.5 < fig.layout.xaxis2.domain[0]  # two columns side by side
    assert "black line" not in " ".join(a.text for a in fig.layout.annotations)
    two = charts.drawdowns(dd[["s0", "s1"]], title="T")
    assert len(two.layout.annotations) == 2 and two.layout.height < fig.layout.height
