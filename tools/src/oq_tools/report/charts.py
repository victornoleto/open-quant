"""One look for every chart in the repository: a Plotly theme, five chart forms, PNG and offline interactive HTML.

Direction: calm precision. White surface (dark: #191919), hairline horizontal grid, no frame, title on the left with
a grey subtitle, one horizontal legend above the plot (nothing at the end of lines), axis titles clear of the ticks, Inter with
tabular figures. Lines are solid (dashes only on request); the legend and the hover values name every series, and
dots also carry a symbol each. In a comparison against a benchmark, the benchmark is black and the study's main
strategy keeps the primary blue (slot 0).

Palettes come from the dataviz method and pass its validator in both modes (categorical, fixed order, never cycled;
light slots 2-5 sit below 3:1 on white, so the legend and hover values are always on). A ninth series is
refused: fold the tail into "Other" or split the figure.

PNG export goes through kaleido, which drives a local Chrome. HTML embeds plotly.js (no CDN) and a light/dark
toggle that starts from the reader's system setting.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

LIGHT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
DARK = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
BENCHMARK = {"light": "#000000", "dark": "#efefef"}  # black on white; the text ink on the dark surface
DASHES = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot", "solid", "dash"]
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "triangle-down", "x", "star", "hexagon"]
SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING_NEGATIVE = ["#b3261e", "#dc3c3d", "#f08a8a"]  # red arm, dark to light, toward the neutral midpoint
NEUTRAL = "#efefef"
GAIN, LOSS = "#0aac23", "#dc3c3d"  # status: always paired with a sign in the text, never alone
FONT = 'Inter, "IBM Plex Sans", system-ui, sans-serif'
INK = {"light": {"surface": "#ffffff", "text": "#191919", "muted": "#666666", "grid": "#ececec", "axis": "#bdbdbd"},
       "dark": {"surface": "#191919", "text": "#efefef", "muted": "#9c9c9c", "grid": "#2c2c2c", "axis": "#555555"}}
WIDTH, HEIGHT = 1200, 675
TOP = 136  # px above the plot: title (28), subtitle (56), legend row (96)


def theme(mode: str = "light") -> go.layout.Template:
    """The template every chart uses (`mode` "light" or "dark")."""
    if mode not in INK:
        raise ValueError(f"theme mode is light or dark, got {mode!r}")
    ink, axis = INK[mode], dict(showgrid=False, zeroline=False, showline=True, ticks="outside", ticklen=4,
                                automargin=True)
    return go.layout.Template(layout=dict(
        font=dict(family=FONT, size=13, color=ink["text"]), colorway=LIGHT if mode == "light" else DARK,
        paper_bgcolor=ink["surface"], plot_bgcolor=ink["surface"], separators=".,",
        title=dict(x=0, xref="paper", xanchor="left", yref="container", yanchor="top", font=dict(size=19, color=ink["text"]),
                   subtitle=dict(font=dict(size=13, color=ink["muted"]))),
        margin=dict(l=64, r=120, t=TOP, b=56),
        xaxis=dict(**axis, linecolor=ink["axis"], tickcolor=ink["axis"], tickfont=dict(color=ink["muted"]),
                   title=dict(font=dict(color=ink["muted"], size=13), standoff=12),
                   hoverformat="%b %d, %Y",
                   rangeselector=dict(bgcolor="rgba(0,0,0,0)", activecolor=ink["grid"],
                                      font=dict(color=ink["text"], size=12))),
        yaxis=dict(showgrid=True, gridcolor=ink["grid"], zeroline=False, showline=False, ticks="", automargin=True,
                   tickfont=dict(color=ink["muted"]), title=dict(font=dict(color=ink["muted"], size=13), standoff=16),
                   hoverformat=".4~g"),
        legend=dict(orientation="h", x=0, xanchor="left", yref="container", yanchor="top", bgcolor="rgba(0,0,0,0)",
                    font=dict(color=ink["muted"])),
        annotationdefaults=dict(font=dict(color=ink["muted"], size=12), showarrow=False),
        hovermode="x unified", hoverlabel=dict(font=dict(family=FONT), bgcolor=ink["surface"],
                                              bordercolor=ink["axis"])))


def color_for(name: str, names: list[str], mode: str = "light") -> str:
    """The series' color: its slot in `names` (the full, stable series list), so a filter never repaints it."""
    return (LIGHT if mode == "light" else DARK)[list(names).index(name)]


def _slots(names: list[str]) -> list[int]:
    if len(names) > len(LIGHT):
        raise ValueError(f"{len(names)} series: at most {len(LIGHT)} can be told apart; fold the tail into 'Other' "
                         "or split the figure")
    return list(range(len(names)))


def _meta(i: int) -> dict:
    return {"oq": {"light": LIGHT[i], "dark": DARK[i]}}  # read by the HTML theme toggle


def _layout(fig: go.Figure, title: str, subtitle: str | None, y_title: str | None, height: int = HEIGHT) -> go.Figure:
    # Fixed pixel rows, whatever the height: title, then subtitle, then the legend, then the plot.
    fig.update_layout(template=theme("light"), title=dict(text=f"<b>{title}</b>", subtitle_text=subtitle,
                                                          y=1 - 20 / height),
                      legend_y=1 - (96 if subtitle else 70) / height, yaxis_title=y_title, height=height, width=WIDTH,
                      margin_t=TOP if fig.layout.showlegend is not False else TOP - 40)  # no legend row to keep
    return fig


def line(df: pd.DataFrame, *, title: str, subtitle: str | None = None, y_title: str | None = None,
         x_title: str | None = None, log: bool = False, percent: bool = False,
         names: list[str] | None = None, benchmark: str | None = None, dashes: bool = False) -> go.Figure:
    """One solid line per column (index = x). `names` is the full series list when `df` shows only some of them.

    `benchmark` names the column drawn in black, under the others and last in the legend; the remaining series take
    the palette slots in order, so the first one (the study's main strategy) is the primary blue. `dashes=True` gives
    each series its own dash too, for the rare figure that needs it (print in greyscale, many overlapping lines)."""
    if benchmark is not None and benchmark not in df.columns:
        raise ValueError(f"benchmark {benchmark!r} is not a column of the frame: {list(df.columns)}")
    names = [n for n in (names or df.columns) if n != benchmark]
    _slots(names)
    fig = go.Figure()
    if benchmark is not None:
        fig.add_trace(go.Scatter(x=df.index, y=df[benchmark], name=str(benchmark), mode="lines", legendrank=2000,
                                 meta={"oq": BENCHMARK}, line=dict(color=BENCHMARK["light"], width=2)))
    for col in (c for c in df.columns if c != benchmark):
        i = names.index(col)
        fig.add_trace(go.Scatter(x=df.index, y=df[col], name=str(col), mode="lines", meta=_meta(i), legendrank=1000 + i,
                                 line=dict(color=LIGHT[i], dash=DASHES[i] if dashes else "solid", width=2)))
    if isinstance(df.index, pd.DatetimeIndex):
        fig.update_xaxes(rangeselector=dict(buttons=[dict(count=1, step="year", stepmode="backward", label="1Y"),
                                                     dict(count=5, step="year", stepmode="backward", label="5Y"),
                                                     dict(count=10, step="year", stepmode="backward", label="10Y"),
                                                     dict(step="all", label="All")],
                                            x=1, xanchor="right", y=1.0, yanchor="bottom"))
    fig.update_xaxes(title_text=x_title)
    fig.update_yaxes(type="log" if log else None, tickformat=".0%" if percent else ("~g" if log else None),
                     hoverformat=".1%" if percent else None)
    fig.update_layout(showlegend=len(df.columns) > 1)
    return _layout(fig, title, subtitle, y_title)


def area(series: pd.Series, *, title: str, subtitle: str | None = None, y_title: str | None = None,
         slot: int = 0) -> go.Figure:
    """A drawdown (fraction at or below zero) filled down from zero."""
    if (series.dropna() > 0).any():
        raise ValueError("area() draws drawdowns: every value must be at or below zero")
    fig = go.Figure(go.Scatter(x=series.index, y=series, name=str(series.name or ""), mode="lines", fill="tozeroy",
                               meta=_meta(slot), line=dict(color=LIGHT[slot], width=1.5),
                               fillcolor=LIGHT[slot] + "33"))
    fig.update_yaxes(tickformat=".0%", hoverformat=".1%")
    fig.update_layout(showlegend=False)
    return _layout(fig, title, subtitle, y_title)


def drawdowns(df: pd.DataFrame, *, title: str, subtitle: str | None = None, benchmark: str | None = None,
              names: list[str] | None = None, freq: str | None = "W") -> go.Figure:
    """Drawdowns (fractions at or below zero) as stacked panels: one filled series each, on one shared depth scale,
    with `benchmark` as a thin black line behind every panel. Overlaid on one axis, drawdowns that sit near zero and
    cross all the time cannot be told apart; panels read as "above or below the black line", with no color needed.

    A date index is resampled to the worst value of each `freq` period (None keeps it as is): the troughs stay exact,
    the day-to-day noise goes. Each panel names its series and its worst depth in text."""
    if benchmark is not None and benchmark not in df.columns:
        raise ValueError(f"benchmark {benchmark!r} is not a column of the frame: {list(df.columns)}")
    if (df.dropna(how="all") > 0).any().any():
        raise ValueError("drawdowns() draws drawdowns: every value must be at or below zero")
    if freq and isinstance(df.index, pd.DatetimeIndex):
        df = df.resample(freq).min().dropna(how="all")
    names = [n for n in (names or df.columns) if n != benchmark]
    _slots(names)
    panels = [c for c in df.columns if c != benchmark]
    # One column keeps every panel on the same time axis; past four series it grows too tall, so two columns.
    n = len(panels)
    cols = 1 if n <= 4 else 2
    rows, panel, gap = -(-n // cols), 260 if n <= 2 else 200, 56  # px: the gap stays one label row
    fig = make_subplots(rows=rows, cols=cols, shared_xaxes="all", horizontal_spacing=0.06,
                        vertical_spacing=gap / (rows * panel + (rows - 1) * gap))
    for k, col in enumerate(panels):
        r, c, i = k // cols + 1, k % cols + 1, names.index(col)
        if benchmark is not None:
            fig.add_trace(go.Scatter(x=df.index, y=df[benchmark], name=str(benchmark), mode="lines", meta={"oq": BENCHMARK},
                                     line=dict(color=BENCHMARK["light"], width=1, dash="solid")), row=r, col=c)
        fig.add_trace(go.Scatter(x=df.index, y=df[col], name=str(col), mode="lines", fill="tozeroy", meta=_meta(i),
                                 line=dict(color=LIGHT[i], width=1.5), fillcolor=LIGHT[i] + "33"), row=r, col=c)
        text = f"<b>{col}</b>  worst {df[col].min():.1%}"
        if benchmark is not None and k == 0:  # said once; the black line means the same in every panel
            text += f"   ·   black line: {benchmark}, worst {df[benchmark].min():.1%}"
        axes = fig.get_subplot(r, c)
        x, y = axes.xaxis.plotly_name.replace("axis", ""), axes.yaxis.plotly_name.replace("axis", "")
        fig.add_annotation(text=text, xref=f"{x} domain", yref=f"{y} domain", x=0, y=1, xanchor="left",
                           yanchor="bottom", yshift=6, font=dict(size=13))
        fig.update_yaxes(matches="y" if k else None, showticklabels=c == 1, row=r, col=c)
        fig.update_xaxes(showticklabels=k + cols >= n, row=r, col=c)  # dates under the last panel of each column
    fig.update_yaxes(tickformat=".0%", hoverformat=".1%")
    fig.update_layout(showlegend=False)
    fig = _layout(fig, title, subtitle, None, height=TOP + 8 + rows * panel + (rows - 1) * gap + 56)
    return fig.update_layout(margin_t=TOP + 8)  # the first panel's label takes the legend's row


def bar(df: pd.DataFrame, *, title: str, subtitle: str | None = None, y_title: str | None = None,
        orientation: str = "v", value_format: str | None = None) -> go.Figure:
    """Grouped bars: index = categories, one bar series per column; `value_format` prints each value at the bar."""
    fig = go.Figure()
    for i in _slots(list(df.columns)):
        col = df.columns[i]
        cats, vals = list(df.index), list(df[col])
        text = [value_format.format(v) for v in vals] if value_format else None
        xy = dict(x=vals, y=cats) if orientation == "h" else dict(x=cats, y=vals)
        fig.add_trace(go.Bar(**xy, name=str(col), orientation=orientation, meta=_meta(i), text=text,
                             textposition="outside", cliponaxis=False,
                             marker=dict(color=LIGHT[i], line=dict(width=0)), hoverinfo="x+y+name"))
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08, showlegend=len(df.columns) > 1,
                      hovermode="closest")
    if orientation == "h":
        fig.update_xaxes(showgrid=True, gridcolor=INK["light"]["grid"], showline=False, ticks="")
        fig.update_yaxes(showgrid=False, autorange="reversed", ticklabelstandoff=14)
        if value_format:  # room for the printed value past the longest bar, so it never runs over the labels
            lo, hi = min(0.0, float(df.min().min())), max(0.0, float(df.max().max()))
            pad = 0.14 * (hi - lo or 1.0)
            fig.update_xaxes(range=[lo - pad if lo < 0 else 0, hi + pad if hi > 0 else 0])
    return _layout(fig, title, subtitle, y_title, height=max(360, 90 + 44 * len(df) * (1 if orientation == "h" else 0)))


def dot(df: pd.DataFrame, *, title: str, subtitle: str | None = None, x_title: str | None = None,
        log: bool = False) -> go.Figure:
    """A dot plot: one row per index entry, one symbol and color per column (compare many series per category)."""
    fig = go.Figure()
    for i in _slots(list(df.columns)):
        col = df.columns[i]
        fig.add_trace(go.Scatter(x=df[col], y=list(df.index), name=str(col), mode="markers", meta=_meta(i),
                                 marker=dict(color=LIGHT[i], symbol=SYMBOLS[i], size=10,
                                             line=dict(color=INK["light"]["surface"], width=1.5))))
    fig.update_xaxes(type="log" if log else None, title_text=x_title, showgrid=True,
                     gridcolor=INK["light"]["grid"], showline=False, ticks="")
    fig.update_yaxes(showgrid=False, autorange="reversed")
    fig.update_layout(hovermode="y unified")
    return _layout(fig, title, subtitle, None, height=max(360, 140 + 34 * len(df)))


def _scale(colors: list[str]) -> list[list]:
    return [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]


def heatmap(df: pd.DataFrame, *, title: str, subtitle: str | None = None, diverging: bool = False,
            text: pd.DataFrame | None = None, z: pd.DataFrame | None = None) -> go.Figure:
    """Rows × columns colored by value: one blue hue light to dark, or red ↔ grey ↔ blue around zero.
    `text` (same shape) is printed in each cell; `z` overrides the values used for color (a log scale, say)."""
    colors = DIVERGING_NEGATIVE + [NEUTRAL] + SEQUENTIAL[2::2] if diverging else SEQUENTIAL
    values = df if z is None else z
    fig = go.Figure(go.Heatmap(z=values.to_numpy(), x=[str(c) for c in df.columns], y=[str(r) for r in df.index],
                               colorscale=_scale(colors), zmid=0 if diverging else None, xgap=2, ygap=2,
                               text=None if text is None else text.to_numpy(), showscale=False,
                               texttemplate="%{text}" if text is not None else None,
                               customdata=df.to_numpy(), hovertemplate="%{y} · %{x}: %{customdata:.4g}<extra></extra>"))
    fig.update_xaxes(side="top", showline=False, ticks="")
    fig.update_yaxes(showgrid=False, autorange="reversed")
    fig.update_layout(hovermode="closest")
    return _layout(fig, title, subtitle, None, height=max(360, 140 + 40 * len(df)))


def scatter(df: pd.DataFrame, *, x: str, y: str, label: str, title: str, subtitle: str | None = None,
            color: str | None = None, x_title: str | None = None, y_title: str | None = None) -> go.Figure:
    """Points labeled by `label`; `color` splits them into at most 3 groups (the all-pairs-safe cap)."""
    groups = list(dict.fromkeys(df[color])) if color else [None]
    if len(groups) > 3:
        raise ValueError(f"scatter() tells at most 3 colour groups apart, got {len(groups)}; facet instead")
    fig = go.Figure()
    for i, g in enumerate(groups):
        part = df if g is None else df[df[color] == g]
        fig.add_trace(go.Scatter(x=part[x], y=part[y], text=part[label], name=str(g or ""), mode="markers+text",
                                 textposition="top center", meta=_meta(i),
                                 marker=dict(color=LIGHT[i], symbol=SYMBOLS[i], size=10,
                                             line=dict(color=INK["light"]["surface"], width=1.5))))
    fig.update_xaxes(title_text=x_title or x, showgrid=True, gridcolor=INK["light"]["grid"])
    fig.update_layout(hovermode="closest", showlegend=color is not None)
    return _layout(fig, title, subtitle, y_title or y)


TOGGLE = """
<button id="oq-theme-toggle" type="button"
  style="position:fixed;bottom:16px;right:16px;font:13px Inter,system-ui,sans-serif;padding:6px 12px;
  border-radius:6px;border:1px solid #bdbdbd;background:transparent;color:inherit;cursor:pointer">Dark theme</button>
<script>
(function () {
  var gd = document.getElementById("oq-fig"), themes = %s, ink = %s;
  function apply(mode) {
    var t = themes[mode].layout, i = ink[mode];
    document.body.style.background = i.surface; document.body.style.color = i.text;
    Plotly.relayout(gd, {template: themes[mode]});
    var upd = {"line.color": [], "marker.color": [], "fillcolor": []};
    gd.data.forEach(function (tr) {
      var c = tr.meta && tr.meta.oq ? tr.meta.oq[mode] : null;
      upd["line.color"].push(c); upd["marker.color"].push(tr.type === "heatmap" ? undefined : c);
      upd["fillcolor"].push(tr.fill && c ? c + "33" : undefined);
    });
    Plotly.restyle(gd, upd);
    gd.dataset.mode = mode;
    document.getElementById("oq-theme-toggle").textContent = mode === "dark" ? "Light theme" : "Dark theme";
  }
  var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  apply(dark ? "dark" : "light");
  document.getElementById("oq-theme-toggle").onclick = function () {
    apply(gd.dataset.mode === "dark" ? "light" : "dark");
  };
})();
</script>
"""


def save(fig: go.Figure, path: Path) -> Path:
    """Writes `fig` as `.png` (1200 px wide, 2× scale, light) or `.html` (offline, light/dark toggle)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".png":
        fig = go.Figure(fig).update_xaxes(rangeselector_visible=False)  # buttons mean nothing on a still image
        fig.write_image(path, width=fig.layout.width or WIDTH, height=fig.layout.height or HEIGHT, scale=2)
    elif path.suffix == ".html":
        themes = {m: theme(m).to_plotly_json() for m in INK}
        fig = go.Figure(fig).update_layout(width=None, autosize=True)  # the page width, not the PNG's
        html = fig.to_html(include_plotlyjs=True, full_html=True, div_id="oq-fig", default_width="100%",
                           config={"displaylogo": False, "responsive": True})
        toggle = TOGGLE % (json.dumps(themes), json.dumps(INK))
        path.write_text(html.replace("</body>", toggle + "</body>"))
    else:
        raise ValueError(f"{path}: charts are saved as .png or .html")
    return path
