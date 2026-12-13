"""What Bise says about the Analysis charts, from small hand-made tables."""
import numpy as np
import pandas as pd

from uwsn.analysis import Analyzer
from uwsn.dashboard import charts, data, insights

NAMES = {"a": "Esplanade", "b": "Passage"}


def readings():
    """Two days of 10-min readings: Esplanade windy from the north-east, Passage calm and warmer."""
    ts = pd.date_range("2026-12-01", periods=288, freq="10min", tz="UTC")
    hour = ts.tz_convert("Europe/Zurich").hour
    rows = []
    for dev, base, temp in (("a", 3.0, -1.0), ("b", 0.8, 2.0)):
        speed = base + np.where((hour >= 12) & (hour < 16), 2.0, 0.0)
        rows.append(pd.DataFrame({"device_id": dev, "ts": ts, "mean_speed_ms": speed, "gust_ms": speed * 1.5,
                                  "std_speed_ms": 0.3, "mean_dir_deg": 45.0, "temp_c": temp, "flags": 0}))
    return pd.concat(rows, ignore_index=True)


def test_glance_tiles():
    tiles = {t["label"]: t for t in insights.glance(readings(), NAMES)}
    assert tiles["Windiest spot"]["spot"] == "Esplanade"
    assert tiles["Most sheltered"]["spot"] == "Passage" and tiles["Most sheltered"]["value"] == "83%"
    assert tiles["Strongest gust"]["value"] == "7.5 m/s"
    assert tiles["Coldest moment"]["value"] == "-1.0 °C"


def test_wind_and_temperature_texts():
    df = readings()
    wind = insights.wind_over_time(df, NAMES)
    assert wind["now"].startswith("Esplanade was the windiest spot")
    assert "Passage was calm 83% of the time, against 0% at Esplanade" in wind["now"]
    temp = insights.temperature(df, NAMES)
    assert "Passage was the warmest spot on average, 3.0 °C warmer than Esplanade" in temp["now"]
    assert "It froze on 3 days." in temp["now"]          # 48 h from midnight UTC touch three Swiss dates


def test_typical_day_and_rose():
    df = readings()
    hourly = Analyzer(df).hourly()
    day = insights.hour_of_day(data.by_hour_of_day(hourly), NAMES)
    assert "peaks around 12:00" in day["now"] and "At lunchtime, Passage is the most sheltered" in day["now"]
    roses = {d: Analyzer(df).wind_rose(d) for d in NAMES}
    rose = insights.wind_rose(roses, NAMES)
    assert "Esplanade: mostly from the north-east (100% of the time)" in rose["now"]
    assert "the bise itself" in rose["now"]


def test_empty_period_does_not_break():
    empty = readings().iloc[0:0]
    assert insights.glance(empty, NAMES) == []
    assert "no wind data" in insights.wind_over_time(empty, NAMES)["now"]


def test_charts_build():
    df = readings()
    colors = charts.sensor_color_map(NAMES)
    hourly = Analyzer(df).hourly()
    assert charts.wind_over_time(df, NAMES, colors).data
    assert charts.temperature(hourly, NAMES, colors).data
    assert charts.hour_of_day(data.by_hour_of_day(hourly), NAMES, colors).data
    roses = {d: Analyzer(df).wind_rose(d) for d in NAMES}
    fig = charts.wind_rose_figure(roses, NAMES, n_cols=2)
    assert "mostly from NE" in fig.layout.annotations[0].text


def test_dark_charts_use_the_dark_palette():
    df = readings()
    colors = charts.sensor_color_map(NAMES, dark=True)
    assert colors["a"] == charts.DARK["sensors"][0]
    fig = charts.wind_over_time(df, NAMES, colors, dark=True)
    assert fig.layout.legend.font.color == charts.DARK["ink"]
    roses = {d: Analyzer(df).wind_rose(d) for d in NAMES}
    assert "brighter orange" in insights.wind_rose(roses, NAMES, dark=True)["how"]
    assert charts.wind_rose_figure(roses, NAMES, n_cols=2, dark=True).data
