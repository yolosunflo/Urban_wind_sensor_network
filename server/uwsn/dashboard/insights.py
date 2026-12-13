"""What Bise says about the Analysis charts: the headline tiles and, for each chart, how to read it and
what it shows for the chosen sensors and period. Plain sentences worked out from the data (no model), so
they are quick and always match the numbers on screen. Every function takes the same tables as the charts."""
from __future__ import annotations

import pandas as pd

from uwsn.dashboard.data import LOCAL_TZ

CALM_MS, WINDY_MS = 1.5, 5.0          # the bands on the wind chart: calm below 1.5 m/s, windy from 5 m/s
FREEZING_C = 0.0
COMPASS_16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
WORDS = {"N": "north", "NNE": "north-north-east", "NE": "north-east", "ENE": "east-north-east", "E": "east",
         "ESE": "east-south-east", "SE": "south-east", "SSE": "south-south-east", "S": "south",
         "SSW": "south-south-west", "SW": "south-west", "WSW": "west-south-west", "W": "west",
         "WNW": "west-north-west", "NW": "north-west", "NNW": "north-north-west"}
BISE_SECTORS = {"NNE", "NE", "ENE"}   # the bise, Lake Geneva's cold north-easterly


def _when(ts) -> str:
    return pd.Timestamp(ts).tz_convert(LOCAL_TZ).strftime("%a %-d %b at %H:%M")


def _pct(x: float) -> str:
    return f"{round(x)}%"


def sector_name(deg: float) -> str:
    return COMPASS_16[int(((deg % 360) + 11.25) // 22.5) % 16]


def glance(df: pd.DataFrame, names: dict[str, str]) -> list[dict]:
    """The headline tiles above the charts. `df`: the usable 10-min readings of the chosen period."""
    w = df.dropna(subset=["mean_speed_ms"])
    if w.empty:
        return []
    mean = w.groupby("device_id")["mean_speed_ms"].mean()
    calm = w.assign(c=w["mean_speed_ms"] < CALM_MS).groupby("device_id")["c"].mean() * 100
    tiles = [
        {"label": "Windiest spot", "value": f"{mean.max():.1f} m/s", "spot": names[mean.idxmax()],
         "note": "mean wind over the period"},
        {"label": "Most sheltered", "value": _pct(calm.max()), "spot": names[calm.idxmax()],
         "note": f"of the time calm, under {CALM_MS:g} m/s"},
    ]
    g = df.dropna(subset=["gust_ms"])
    if not g.empty:
        top = g.loc[g["gust_ms"].idxmax()]
        tiles.append({"label": "Strongest gust", "value": f"{top['gust_ms']:.1f} m/s",
                      "spot": names[top["device_id"]], "note": _when(top["ts"])})
    t = df.dropna(subset=["temp_c"])
    if not t.empty:
        lo = t.loc[t["temp_c"].idxmin()]
        tiles.append({"label": "Coldest moment", "value": f"{lo['temp_c']:.1f} °C",
                      "spot": names[lo["device_id"]], "note": _when(lo["ts"])})
    return tiles


def wind_over_time(series: pd.DataFrame, names: dict[str, str]) -> dict:
    how = (f"Each line is one spot: the higher it goes, the windier it was. The shaded bands are calm "
           f"(under {CALM_MS:g} m/s), breezy and windy (from {WINDY_MS:g} m/s). The pale blue stripes are "
           f"nights, so you can see the wind rise and fall with the day. The orange dot marks the windiest moment.")
    w = series.dropna(subset=["mean_speed_ms"])
    if w.empty:
        return {"how": how, "now": "There is no wind data in this period."}
    mean = w.groupby("device_id")["mean_speed_ms"].mean().sort_values(ascending=False)
    top = w.loc[w["mean_speed_ms"].idxmax()]
    calm = (w.assign(c=w["mean_speed_ms"] < CALM_MS).groupby("device_id")["c"].mean() * 100).sort_values()
    now = (f"{names[mean.index[0]]} was the windiest spot, at {mean.iloc[0]:.1f} m/s on average. "
           f"The windiest moment was {top['mean_speed_ms']:.1f} m/s at {names[top['device_id']]}, "
           f"{_when(top['ts'])}.")
    if len(calm) > 1:
        now += (f" {names[calm.index[-1]]} was calm {_pct(calm.iloc[-1])} of the time, "
                f"against {_pct(calm.iloc[0])} at {names[calm.index[0]]}.")
    return {"how": how, "now": now}


def temperature(series: pd.DataFrame, names: dict[str, str]) -> dict:
    how = ("Each line is the air temperature at one spot. The dashed blue line is freezing (0 °C) and the "
           "pale blue stripes are nights. Lines that sit apart show spots that are warmer or colder than the rest.")
    t = series.dropna(subset=["temp_c"])
    if t.empty:
        return {"how": how, "now": "There is no temperature data in this period."}
    mean = t.groupby("device_id")["temp_c"].mean().sort_values()
    lo, hi = t.loc[t["temp_c"].idxmin()], t.loc[t["temp_c"].idxmax()]
    now = (f"It ranged from {lo['temp_c']:.1f} °C ({names[lo['device_id']]}, {_when(lo['ts'])}) "
           f"to {hi['temp_c']:.1f} °C ({names[hi['device_id']]}, {_when(hi['ts'])}).")
    if len(mean) > 1:
        now += (f" {names[mean.index[-1]]} was the warmest spot on average, "
                f"{mean.iloc[-1] - mean.iloc[0]:.1f} °C warmer than {names[mean.index[0]]}.")
    frost = t[t["temp_c"] < FREEZING_C]
    if not frost.empty:
        days = frost["ts"].dt.tz_convert(LOCAL_TZ).dt.date.nunique()
        now += f" It froze on {days} day{'s' if days != 1 else ''}."
    return {"how": how, "now": now}


def hour_of_day(cycle: pd.DataFrame, names: dict[str, str]) -> dict:
    how = ("This folds the whole period into one average day: for each hour, how windy it usually is. "
           "The shaded hours are night. Each dot marks the hour when that spot is usually windiest.")
    c = cycle.dropna(subset=["mean_speed_ms"])
    if c.empty:
        return {"how": how, "now": "There is not enough data yet for an average day."}
    allspots = c.groupby("hour")["mean_speed_ms"].mean()
    peak, low = int(allspots.idxmax()), int(allspots.idxmin())
    now = (f"The wind usually peaks around {peak:02d}:00 ({allspots.max():.1f} m/s on average) and is "
           f"calmest around {low:02d}:00 ({allspots.min():.1f} m/s).")
    lunch = c[c["hour"].between(11, 14)].groupby("device_id")["mean_speed_ms"].mean()
    if len(lunch) > 1:
        now += f" At lunchtime, {names[lunch.idxmin()]} is the most sheltered spot ({lunch.min():.1f} m/s)."
    return {"how": how, "now": now}


def dominant(rose: pd.DataFrame) -> tuple[str, float]:
    """The direction the wind most often comes from, and how often (percent)."""
    by = rose.groupby("sector_deg")["frequency"].sum()
    return sector_name(by.idxmax()), float(by.max())


def wind_rose(roses: dict[str, pd.DataFrame], names: dict[str, str], dark: bool = False) -> dict:
    how = ("Each petal points to where the wind comes from, like a compass: up is north. A longer petal "
           f"means the wind blows from there more often, and {'brighter' if dark else 'darker'} orange means stronger wind.")
    parts = []
    for dev, rose in roses.items():
        if rose["count"].sum() == 0:
            continue
        sector, share = dominant(rose)
        parts.append(f"{names[dev]}: mostly from the {WORDS[sector]} ({_pct(share)} of the time)")
    if not parts:
        return {"how": how, "now": "There is no direction data in this period."}
    now = ". ".join(parts) + "."
    if any(dominant(r)[0] in BISE_SECTORS for r in roses.values() if r["count"].sum()):
        now += " A north-easterly is the bise itself, the cold wind I am named after."
    return {"how": how, "now": now}
