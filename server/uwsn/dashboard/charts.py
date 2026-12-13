"""Plotly figures for the Analysis page, in Bise's colours. Each function takes DataFrames and returns a Figure.

The look: warm ink text on the white card, Bise orange for the first spot, soft glowing lines, the wind
bands (calm, breezy, windy) and the nights shaded behind the data, and the key moment labelled on the
chart, so a glance is enough. Times are shown in Swiss time. Every figure takes `dark` for the dark theme."""
from __future__ import annotations

import math
from datetime import timedelta

import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from uwsn.dashboard.data import LOCAL_TZ
from uwsn.dashboard.insights import CALM_MS, WINDY_MS, dominant

# Two palettes, one per theme. Sensors: Bise orange, lake blue, teal, then more, the same in every chart.
LIGHT = dict(
    sensors=["#E8590C", "#2F6FB0", "#2A9D8F", "#9C4F7A", "#F2A33A", "#3D3530", "#B08968", "#E0465A"],
    speed=[[0.0, "#FFE3CC"], [0.25, "#FFB27A"], [0.5, "#F97B2B"], [0.75, "#C2410C"], [1.0, "#6E2205"]],
    ink="#1F1A17", muted="#6F645B", faint="#94887D", night="rgba(47, 111, 176, 0.06)",
    grid="rgba(122, 62, 18, 0.09)", axis="rgba(122, 62, 18, 0.18)", ring="#fff", freezing="#2F6FB0",
    hover=dict(bgcolor="#fff", bordercolor="#F5C9B3"), bubble="rgba(255,255,255,0.95)",
    bands=["rgba(255, 248, 240, 0.9)", "rgba(249, 123, 43, 0.05)", "rgba(232, 89, 12, 0.11)"], windy="#C2410C",
    rose_bg="rgba(255, 248, 240, 0.55)", rose_grid="rgba(122, 62, 18, 0.10)", petal_edge="rgba(255,255,255,0.7)")
DARK = dict(
    sensors=["#F97B2B", "#5AA2E8", "#3CC5B4", "#C27BA8", "#F2B24A", "#E8DCD2", "#C9A27E", "#FF6B7A"],
    speed=[[0.0, "#4A2614"], [0.25, "#8A3A12"], [0.5, "#E8590C"], [0.75, "#F98A3F"], [1.0, "#FFD2A8"]],
    ink="#F5EDE6", muted="#B9AB9F", faint="#8A7D72", night="rgba(122, 160, 255, 0.07)",
    grid="rgba(255, 255, 255, 0.07)", axis="rgba(255, 255, 255, 0.14)", ring="#1A1410", freezing="#7AB8FF",
    hover=dict(bgcolor="#221B16", bordercolor="rgba(249, 123, 43, 0.5)"), bubble="rgba(26, 20, 16, 0.95)",
    bands=["rgba(255, 255, 255, 0.025)", "rgba(249, 123, 43, 0.05)", "rgba(249, 123, 43, 0.13)"], windy="#FF9A5C",
    rose_bg="rgba(255, 255, 255, 0.025)", rose_grid="rgba(255, 255, 255, 0.08)", petal_edge="rgba(20, 16, 13, 0.8)")
SENSOR_COLORS, SPEED_SCALE = LIGHT["sensors"], LIGHT["speed"]
FONT_FAMILY = '-apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, "Helvetica Neue", Arial, sans-serif'


def _t(dark: bool) -> dict:
    return DARK if dark else LIGHT


def _base(t: dict) -> dict:
    return dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family=FONT_FAMILY, size=13, color=t["muted"]),
                hoverlabel=dict(**t["hover"], font=dict(color=t["ink"], size=13, family=FONT_FAMILY)),
                legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(color=t["ink"], size=13),
                            itemclick="toggle", itemdoubleclick="toggleothers"))


def _yaxis(t: dict) -> dict:
    return dict(showgrid=True, gridcolor=t["grid"], griddash="dot", zeroline=False, showline=False,
                ticks="", tickfont=dict(color=t["faint"]), title_font=dict(color=t["muted"], size=12))


def _xaxis(t: dict) -> dict:
    return dict(showgrid=False, showline=True, linecolor=t["axis"], ticks="outside", tickcolor=t["axis"], ticklen=4,
                tickfont=dict(color=t["faint"]))


def sensor_color_map(device_ids, dark: bool = False) -> dict[str, str]:
    colors = _t(dark)["sensors"]
    return {d: colors[i % len(colors)] for i, d in enumerate(sorted(device_ids))}


def _rgba(hex_color: str, alpha: float) -> str:
    r, g, b = pc.hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def _local(series: pd.DataFrame) -> pd.DataFrame:
    return series.assign(ts=series["ts"].dt.tz_convert(LOCAL_TZ).dt.tz_localize(None))


def _nights(fig: go.Figure, start, end, color: str, rows=(None,)) -> None:
    """Pale blue stripes from 18:00 to 07:00 (Swiss time), behind the data. Skipped for long periods."""
    if start is None or (end - start) > pd.Timedelta(days=16):
        return
    day = pd.Timestamp(start).normalize() - timedelta(days=1)
    while day <= end:
        x0, x1 = max(day + timedelta(hours=18), start), min(day + timedelta(hours=31), end)
        if x1 > x0:
            for row in rows:
                kw = dict(row=row, col=1) if row else {}
                fig.add_vrect(x0=x0, x1=x1, fillcolor=color, line_width=0, layer="below", **kw)
        day += timedelta(days=1)


def _line(fig, x, y, name, color, group, hover, showlegend=True, **kw):
    """A smooth line with a soft glow underneath."""
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(width=9, color=_rgba(color, 0.12), shape="spline",
                                                               smoothing=0.6),
                             hoverinfo="skip", showlegend=False, legendgroup=group), **kw)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name=name, legendgroup=group, showlegend=showlegend,
                             line=dict(width=2.4, color=color, shape="spline", smoothing=0.6),
                             hovertemplate=hover), **kw)


def _peak(fig, t, x, y, text, color, ax=0, ay=-34, **kw):
    """A dot on the key moment, with a short label in a small white bubble."""
    fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", hoverinfo="skip", showlegend=False,
                             marker=dict(size=11, color=color, line=dict(width=3, color=t["ring"]))), **kw)
    fig.add_annotation(x=x, y=y, text=text, showarrow=True, arrowhead=0, arrowwidth=1.2, arrowcolor=color,
                       ax=ax, ay=ay, bgcolor=t["bubble"], bordercolor=_rgba(color, 0.45),
                       borderwidth=1, borderpad=5, font=dict(color=t["ink"], size=12), **kw)


def wind_over_time(series: pd.DataFrame, names: dict[str, str], colors: dict[str, str], dark: bool = False) -> go.Figure:
    """Mean wind of every sensor over time, over the calm / breezy / windy bands. NaN hours break the line."""
    t = _t(dark)
    s = _local(series)
    fig = go.Figure()
    top = max(float(s["mean_speed_ms"].max()) if s["mean_speed_ms"].notna().any() else 0, WINDY_MS + 1) * 1.15
    bands = [(0, CALM_MS, t["bands"][0], "calm"), (CALM_MS, WINDY_MS, t["bands"][1], "breezy"),
             (WINDY_MS, top, t["bands"][2], "windy")]
    for y0, y1, color, label in bands:
        fig.add_hrect(y0=y0, y1=y1, fillcolor=color, line_width=0, layer="below")
        fig.add_annotation(xref="paper", x=1.005, xanchor="left", y=(y0 + y1) / 2, text=label, showarrow=False,
                           font=dict(size=11, color=t["windy"] if label == "windy" else t["faint"]))
    _nights(fig, s["ts"].min(), s["ts"].max(), t["night"])
    for dev, d in s.groupby("device_id"):
        _line(fig, d["ts"], d["mean_speed_ms"], names[dev], colors[dev], dev,
              f"<b>{names[dev]}</b> %{{y:.1f}} m/s<extra></extra>")
    w = s.dropna(subset=["mean_speed_ms"])
    if not w.empty:
        p = w.loc[w["mean_speed_ms"].idxmax()]
        _peak(fig, t, p["ts"], p["mean_speed_ms"], f"<b>{p['mean_speed_ms']:.1f} m/s</b> · {names[p['device_id']]}",
              colors[p["device_id"]])
    fig.update_yaxes(title_text="Wind (m/s)", range=[0, top], **_yaxis(t))
    fig.update_xaxes(**_xaxis(t))
    fig.update_layout(height=400, margin=dict(l=0, r=56, t=10, b=0), hovermode="x unified", **_base(t))
    return fig


def temperature(series: pd.DataFrame, names: dict[str, str], colors: dict[str, str], dark: bool = False) -> go.Figure:
    """Air temperature of every sensor over time, with the freezing line."""
    t = _t(dark)
    s = _local(series)
    fig = go.Figure()
    _nights(fig, s["ts"].min(), s["ts"].max(), t["night"])
    w = s.dropna(subset=["temp_c"])
    if not w.empty and w["temp_c"].min() < 3:
        fig.add_hline(y=0, line=dict(color=t["freezing"], width=1.2, dash="dash"), layer="below",
                      annotation_text="freezing", annotation_position="bottom right",
                      annotation_font=dict(color=t["freezing"], size=11))
    for dev, d in s.groupby("device_id"):
        _line(fig, d["ts"], d["temp_c"], names[dev], colors[dev], dev,
              f"<b>{names[dev]}</b> %{{y:.1f}} °C<extra></extra>")
    if not w.empty:
        lo = w.loc[w["temp_c"].idxmin()]
        what = "coldest" if "flags" in series else "coldest hour"          # hourly means smooth the extremes
        _peak(fig, t, lo["ts"], lo["temp_c"], f"<b>{lo['temp_c']:.1f} °C</b> · {what}", colors[lo["device_id"]], ay=30)
    fig.update_yaxes(title_text="Temperature (°C)", **_yaxis(t))
    fig.update_xaxes(**_xaxis(t))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified", **_base(t))
    return fig


def hour_of_day(cycle: pd.DataFrame, names: dict[str, str], colors: dict[str, str], dark: bool = False) -> go.Figure:
    """Mean wind by hour of the day, one soft filled curve per sensor, nights shaded, each peak marked."""
    t = _t(dark)
    fig = go.Figure()
    for x0, x1 in ((-0.5, 6.5), (17.5, 23.5)):
        fig.add_vrect(x0=x0, x1=x1, fillcolor=t["night"], line_width=0, layer="below")
    fig.add_annotation(x=3, y=1, yref="paper", text="night", showarrow=False, font=dict(size=11, color=t["freezing"]))
    fig.add_annotation(x=20.5, y=1, yref="paper", text="evening", showarrow=False, font=dict(size=11, color=t["freezing"]))
    labelled = set()                           # one time label per hour, so two peaks at 13:00 do not overlap
    for dev, d in cycle.groupby("device_id"):
        d = d.sort_values("hour")
        fig.add_trace(go.Scatter(x=d["hour"], y=d["mean_speed_ms"], mode="lines", name=names[dev], legendgroup=dev,
                                 line=dict(width=2.6, color=colors[dev], shape="spline", smoothing=0.8),
                                 fill="tozeroy", fillcolor=_rgba(colors[dev], 0.05),
                                 hovertemplate=f"<b>{names[dev]}</b> %{{y:.1f}} m/s<extra></extra>"))
        if d["mean_speed_ms"].notna().any():
            p = d.loc[d["mean_speed_ms"].idxmax()]
            hour = int(p["hour"])
            text = "" if hour in labelled else f"{hour:02d}:00"
            labelled.add(hour)
            fig.add_trace(go.Scatter(x=[p["hour"]], y=[p["mean_speed_ms"]], mode="markers+text", showlegend=False,
                                     legendgroup=dev, hoverinfo="skip", text=[text],
                                     textposition="top center", textfont=dict(color=colors[dev], size=12),
                                     marker=dict(size=10, color=colors[dev], line=dict(width=3, color=t["ring"]))))
    fig.update_xaxes(range=[-0.5, 23.5], tickvals=list(range(0, 24, 3)),
                     ticktext=[f"{h:02d}:00" for h in range(0, 24, 3)], **_xaxis(t))
    top = float(cycle["mean_speed_ms"].max()) if cycle["mean_speed_ms"].notna().any() else 1
    fig.update_yaxes(title_text="Wind (m/s)", range=[0, top * 1.25], **_yaxis(t))
    fig.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified", **_base(t))
    return fig


def wind_rose_figure(roses: dict[str, pd.DataFrame], titles: dict[str, str], n_cols: int = 4,
                     row_height: int = 340, dark: bool = False) -> go.Figure:
    """One wind rose per sensor in a grid, sharing one radial scale so they can be compared, each titled
    with the direction it mostly comes from. `roses`: device_id -> Analyzer.wind_rose() table."""
    t = _t(dark)
    ids = list(roses)
    n_rows = max(1, math.ceil(len(ids) / n_cols))

    def title(i):
        if roses[i]["count"].sum() == 0:
            return f"<b>{titles.get(i, i)}</b>"
        sector, share = dominant(roses[i])
        return f"<b>{titles.get(i, i)}</b><br><span style='font-size:12px;color:{t["muted"]}'>mostly from {sector}</span>"

    fig = make_subplots(rows=n_rows, cols=n_cols, specs=[[{"type": "polar"}] * n_cols] * n_rows,
                        subplot_titles=[title(i) for i in ids],
                        horizontal_spacing=0.06, vertical_spacing=0.16 / n_rows ** 0.5)
    classes = list(next(iter(roses.values()))["speed_class"].cat.categories) if ids else []
    palette = pc.sample_colorscale(t["speed"], [i / max(len(classes) - 1, 1) for i in range(len(classes))])
    rmax = max((r.groupby("sector_deg")["frequency"].sum().max() for r in roses.values()), default=1)
    rmax = max(5.0, math.ceil(rmax * 1.1 / 5) * 5)
    step = 5 if rmax <= 20 else 10                        # a few rings only, so the labels stay readable

    for k, dev in enumerate(ids):
        row, col = divmod(k, n_cols)
        for cls, color in zip(classes, palette):
            r = roses[dev][roses[dev]["speed_class"] == cls]
            fig.add_trace(go.Barpolar(
                theta=r["sector_deg"], r=r["frequency"], name=cls, legendgroup=cls, showlegend=(k == 0),
                marker=dict(color=color, line=dict(width=1, color=t["petal_edge"])),
                width=[360 / len(r) * 0.92] * len(r),
                hovertemplate="from %{theta}°: %{r:.1f}% of the time<extra>" + cls + "</extra>"),
                row=row + 1, col=col + 1)
    polar = dict(
        angularaxis=dict(direction="clockwise", rotation=90, tickmode="array", tickvals=[0, 90, 180, 270],
                         ticktext=["N", "E", "S", "W"], tickfont=dict(color=t["ink"], size=13),
                         gridcolor=t["rose_grid"], linecolor=t["axis"]),
        radialaxis=dict(range=[0, rmax], ticksuffix="%", angle=45, tickangle=45, showline=False,
                        gridcolor=t["rose_grid"], griddash="dot", tickfont=dict(color=t["faint"], size=10),
                        tickvals=list(range(step, int(rmax) + 1, step)),
                        ticktext=[f"{v}%" for v in range(step, int(rmax) + 1, step)]),      # no "0%" on top of the centre
        bgcolor=t["rose_bg"], hole=0.06)
    fig.update_layout(**{f"polar{'' if i == 0 else i + 1}": polar for i in range(len(ids))})
    base = {**_base(t), "legend": dict(orientation="h", y=-0.04, yanchor="top", x=0.5, xanchor="center",
                                       title=dict(text="Wind speed  ", font=dict(color=t["muted"])),
                                       font=dict(color=t["ink"], size=12))}
    fig.update_layout(height=row_height * n_rows + 90, margin=dict(l=20, r=20, t=80, b=10), bargap=0, **base)
    fig.update_annotations(font=dict(size=15, color=t["ink"]), yshift=34)      # the title sits clear above the "N"
    return fig
