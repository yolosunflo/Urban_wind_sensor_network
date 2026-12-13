"""Plotly figures for the Analysis page. Each function takes DataFrames and returns a Figure."""
from __future__ import annotations

import math

import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# One colour per sensor, the same in every chart (Apple system colours).
SENSOR_COLORS = ["#0071E3", "#FF9500", "#34C759", "#AF52DE", "#FF2D55", "#5AC8FA", "#8E8E93", "#A2845E"]
SPEED_SCALE = [[0.0, "#FFE3CC"], [0.25, "#FFB27A"], [0.5, "#F97B2B"], [0.75, "#C2410C"], [1.0, "#6E2205"]]
_CLEAR = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")   # the glass card shows through
_LEGEND = dict(orientation="h", y=1.04, yanchor="bottom", x=0)


def sensor_color_map(device_ids) -> dict[str, str]:
    return {d: SENSOR_COLORS[i % len(SENSOR_COLORS)] for i, d in enumerate(sorted(device_ids))}


def wind_and_temperature(series: pd.DataFrame, names: dict[str, str], colors: dict[str, str]) -> go.Figure:
    """Mean wind and temperature of every sensor over time. An empty (NaN) hour breaks the line."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08)
    for dev, d in series.groupby("device_id"):
        for row, (col, unit) in enumerate([("mean_speed_ms", "m/s"), ("temp_c", "°C")], start=1):
            fig.add_trace(go.Scattergl(
                x=d["ts"], y=d[col], mode="lines", name=names[dev], legendgroup=dev, showlegend=row == 1,
                line=dict(width=1.5, color=colors[dev]),
                hovertemplate=f"{names[dev]}: %{{y:.1f}} {unit}<extra></extra>"), row=row, col=1)
    fig.update_yaxes(title_text="Wind (m/s)", rangemode="tozero", row=1, col=1)
    fig.update_yaxes(title_text="Temperature (°C)", row=2, col=1)
    fig.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0), hovermode="x", legend=_LEGEND, **_CLEAR)
    return fig


def hour_of_day(cycle: pd.DataFrame, names: dict[str, str], colors: dict[str, str]) -> go.Figure:
    """Mean wind by hour of the day, one line per sensor."""
    fig = go.Figure()
    for dev, d in cycle.groupby("device_id"):
        fig.add_trace(go.Scatter(x=d["hour"], y=d["mean_speed_ms"], mode="lines", name=names[dev],
                                 line=dict(width=2, color=colors[dev]),
                                 hovertemplate=f"{names[dev]}: %{{y:.1f}} m/s<extra></extra>"))
    fig.update_xaxes(title_text="Hour of day", dtick=3, range=[0, 23])
    fig.update_yaxes(title_text="Wind (m/s)", rangemode="tozero")
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified", legend=_LEGEND, **_CLEAR)
    return fig


def wind_rose_figure(roses: dict[str, pd.DataFrame], titles: dict[str, str], n_cols: int = 4,
                     row_height: int = 330) -> go.Figure:
    """One wind rose per sensor in a grid. All roses share the same radial scale so they can
    be compared. `roses`: device_id -> Analyzer.wind_rose() table."""
    ids = list(roses)
    n_rows = max(1, math.ceil(len(ids) / n_cols))
    fig = make_subplots(rows=n_rows, cols=n_cols, specs=[[{"type": "polar"}] * n_cols] * n_rows,
                        subplot_titles=[titles.get(i, i) for i in ids],
                        horizontal_spacing=0.04, vertical_spacing=0.14 / n_rows ** 0.5)
    classes = list(next(iter(roses.values()))["speed_class"].cat.categories) if ids else []
    palette = pc.sample_colorscale(SPEED_SCALE, [i / max(len(classes) - 1, 1) for i in range(len(classes))])
    rmax = max((r.groupby("sector_deg")["frequency"].sum().max() for r in roses.values()), default=1)
    rmax = max(5.0, math.ceil(rmax * 1.1 / 5) * 5)

    for k, dev in enumerate(ids):
        row, col = divmod(k, n_cols)
        for cls, color in zip(classes, palette):
            r = roses[dev][roses[dev]["speed_class"] == cls]
            fig.add_trace(go.Barpolar(
                theta=r["sector_deg"], r=r["frequency"], name=cls, legendgroup=cls, showlegend=(k == 0),
                marker=dict(color=color, line=dict(width=0)), width=[360 / len(r)] * len(r),
                hovertemplate="from %{theta}°: %{r:.1f}%<extra>" + cls + "</extra>"),
                row=row + 1, col=col + 1)
    polar = dict(
        angularaxis=dict(direction="clockwise", rotation=90, tickmode="array",
                         tickvals=[0, 90, 180, 270], ticktext=["N", "E", "S", "W"]),
        radialaxis=dict(range=[0, rmax], ticksuffix="%", angle=45, tickangle=45, showline=False,
                        tickvals=list(range(5, int(rmax) + 1, 5)),
                        ticktext=[f"{v}%" for v in range(5, int(rmax) + 1, 5)]),      # no "0%" on top of the centre
        bgcolor="rgba(0,0,0,0)", hole=0.04)
    fig.update_layout(**{f"polar{'' if i == 0 else i + 1}": polar for i in range(len(ids))})
    fig.update_layout(height=row_height * n_rows + 70, margin=dict(l=20, r=20, t=70, b=0),
                      legend=dict(orientation="h", y=-0.02, yanchor="top", x=0.5, xanchor="center",
                                  title=dict(text="Wind speed")), **_CLEAR)
    fig.update_annotations(font=dict(size=15, color="#1F1A17"), yshift=30)      # the sensor name sits clear above the "N"
    return fig
