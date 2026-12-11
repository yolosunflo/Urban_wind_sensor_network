"""What the dashboard shows, worked out from the stored measurements.
Pure pandas, no Streamlit here, so everything can be tested without a browser."""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from uwsn.config import SETTINGS
from uwsn.models import flag_text

LOCAL_TZ = "Europe/Zurich"                    # stored times are UTC, people read Swiss time
ONLINE_MAX_AGE = timedelta(seconds=max(3 * SETTINGS.window_s, 300))      # 3 missed messages
LATE_MAX_AGE = timedelta(hours=3)

# The two limits behind "hot and still". Both are the team's own choice, not a standard.
STILL_MS = 1.0                                # still: wind below this, in m/s
HOT_C = 0.5                                   # hot: this much warmer than the other spots, in degrees C
MIN_HOURS = 24                                # no headline before one full day is measured


# ---------------------------------------------------------------- hot and still

def warmer_than_others(temps: pd.Series | pd.DataFrame):
    """How much warmer each spot is than the mean of the OTHER spots at the same moment.
    One value per sensor, or a table with one column per sensor. NaN if there is no other spot."""
    t = temps.to_frame().T if isinstance(temps, pd.Series) else temps
    others = t.notna().sum(axis=1) - 1
    mean_others = t.rsub(t.sum(axis=1), axis=0).div(others.where(others > 0), axis=0)
    out = t - mean_others
    return out.iloc[0] if isinstance(temps, pd.Series) else out


def verdict(speed: float, warmer: float) -> str:
    """One reading in plain words."""
    if pd.isna(speed):
        return "No reading"
    still = speed < STILL_MS
    if pd.isna(warmer):
        return "Still" if still else "Air moving"
    if warmer >= HOT_C:
        return "Hot and still" if still else "Warmer, air moving"
    return "Still, not warmer" if still else "Air moving"


def hot_and_still(hourly: pd.DataFrame) -> pd.DataFrame:
    """Share of hours each spot was both still and warmer than the other spots, in percent.

    Takes Analyzer.hourly(). One row per sensor: all, day (6-22 h), night, and hours = how many hours
    could be compared. Hours without wind, temperature or a second spot are left out, not guessed."""
    cols = ["all", "day", "night", "hours"]
    if hourly.empty:
        return pd.DataFrame(columns=cols)
    warmer = warmer_than_others(hourly.pivot(index="ts", columns="device_id", values="temp_c").astype(float))
    d = hourly.join(warmer.stack().rename("warmer"), on=["ts", "device_id"]).dropna(
        subset=["mean_speed_ms", "warmer"])
    if d.empty:
        return pd.DataFrame(columns=cols)
    hit = 100.0 * ((d["mean_speed_ms"] < STILL_MS) & (d["warmer"] >= HOT_C))
    is_day = d["ts"].dt.tz_convert(LOCAL_TZ).dt.hour.between(6, 21)
    by = d["device_id"]
    return pd.DataFrame({"all": hit.groupby(by).mean(), "day": hit[is_day].groupby(by).mean(),
                         "night": hit[~is_day].groupby(by).mean(), "hours": hit.groupby(by).size()})[cols]


def headline(table: pd.DataFrame, names: dict[str, str]) -> str:
    if table.empty:
        return "Waiting for two sensors to compare."
    if table["hours"].max() < MIN_HOURS:
        return f"Too early to say: {table['hours'].max()} of {MIN_HOURS} hours measured."
    worst = table["all"].idxmax()
    share = table.loc[worst, "all"]
    if share == 0:
        return "No spot was hot and still."
    return f"{names.get(worst, worst)} is hot and still {share:.0f}% of the time."


def by_hour_of_day(hourly: pd.DataFrame) -> pd.DataFrame:
    """Mean wind for each hour of the day (0-23, Swiss time), per sensor."""
    d = hourly.dropna(subset=["mean_speed_ms"])
    d = d.assign(hour=d["ts"].dt.tz_convert(LOCAL_TZ).dt.hour)
    return d.groupby(["device_id", "hour"], as_index=False)["mean_speed_ms"].mean()


# ---------------------------------------------------------------- live list

def latest_messages(everything: pd.DataFrame, names: dict[str, str], n: int = 200) -> pd.DataFrame:
    """The newest n messages of all sensors, newest first, flagged ones included. One row per message."""
    last = everything.sort_values("ts", ascending=False, kind="stable").head(n)
    return pd.DataFrame({
        "time": last["ts"].dt.tz_convert(LOCAL_TZ), "sensor": last["device_id"].map(names),
        "wind": last["mean_speed_ms"], "gust": last["gust_ms"], "spread": last["std_speed_ms"],
        "direction": last["mean_dir_deg"], "temperature": last["temp_c"], "battery": last["battery_v"],
        "problem": last["flags"].map(lambda f: flag_text(f) if f else "")}).reset_index(drop=True)


# ---------------------------------------------------------------- network health

def humanize_age(age: timedelta) -> str:
    minutes = int(age.total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    hours = minutes // 60
    return f"{hours} h ago" if hours < 48 else f"{hours // 24} d {hours % 24} h ago"


def network_health(everything: pd.DataFrame, now: datetime) -> pd.DataFrame:
    """Each sensor's state now, from its newest message: status, age, battery_v, low_battery."""
    last = everything.sort_values("ts").groupby("device_id", sort=False).tail(1).set_index("device_id")
    age = last["ts"].map(lambda t: now - t.to_pydatetime())
    last = last.loc[age.sort_values().index]
    return pd.DataFrame({
        "status": age.map(lambda a: "Online" if a <= ONLINE_MAX_AGE else
                          "Late" if a <= LATE_MAX_AGE else "Offline"),
        "age": age.map(humanize_age), "battery_v": last["battery_v"],
        "low_battery": last["battery_v"] < SETTINGS.low_battery_v}).loc[last.index]


def attention_items(health: pd.DataFrame, names: dict[str, str]) -> list[str]:
    """One sentence for everything in the network that needs a person."""
    items = []
    for dev, h in health.iterrows():
        name = f"**{names.get(dev, dev)}**"
        if h["status"] != "Online":
            items.append(f"{name} is {h['status'].lower()}, last message {h['age']}.")
        if h["low_battery"]:
            items.append(f"{name} has a low battery ({h['battery_v']:.2f} V).")
    return items
