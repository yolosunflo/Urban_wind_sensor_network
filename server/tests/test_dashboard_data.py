from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from uwsn.dashboard import data
from uwsn.export import DataExporter
from uwsn.models import QualityFlag, flag_text

T0 = pd.Timestamp("2026-11-01", tz="UTC")
NOW = datetime(2026, 11, 2, tzinfo=timezone.utc)


def hourly(rows):
    """rows: (device, hour after T0, speed, temperature)"""
    return pd.DataFrame([dict(device_id=d, ts=T0 + pd.Timedelta(hours=h), mean_speed_ms=s, temp_c=t)
                         for d, h, s, t in rows])


# ---------------------------------------------------------------- hot and still

@pytest.mark.parametrize("speed, warmer, words", [
    (0.3, 1.0, "Hot and still"), (3.0, 1.0, "Warmer, air moving"),
    (0.3, 0.0, "Still, not warmer"), (3.0, 0.0, "Air moving"),
    (0.99, 0.5, "Hot and still"), (1.0, 0.49, "Air moving"),      # the two limits
    (0.3, np.nan, "Still"), (np.nan, 1.0, "No reading")])
def test_verdict(speed, warmer, words):
    assert data.verdict(speed, warmer) == words


def test_warmer_than_the_other_spots_at_the_same_moment():
    w = data.warmer_than_others(pd.Series({"a": 10.0, "b": 12.0, "c": np.nan}))
    assert w["a"] == -2 and w["b"] == 2 and np.isnan(w["c"])
    assert np.isnan(data.warmer_than_others(pd.Series({"a": 10.0}))["a"])      # nothing to compare with


def test_hot_and_still_share_by_day_and_by_night():
    # "a" is always 2 degrees warmer; still only at night. "b" is still all the time but cooler.
    h = hourly([(d, k, s, t) for k in range(24)
                for d, s, t in [("a", 3.0 if 5 <= k < 21 else 0.2, 12.0), ("b", 0.2, 10.0)]])
    out = data.hot_and_still(h)                                  # 5-21 h UTC = 6-22 h Swiss winter time
    assert out.loc["a", "day"] == 0 and out.loc["a", "night"] == 100
    assert out.loc["a", "all"] == pytest.approx(100 * 8 / 24)
    assert out.loc["b", ["day", "night", "all"]].tolist() == [0, 0, 0]


def test_hours_that_cannot_be_compared_are_left_out():
    h = hourly([("a", 0, 0.2, 12.0), ("b", 0, 0.2, 10.0),
                ("a", 1, 0.2, 12.0),                             # b is missing
                ("a", 2, 0.2, np.nan), ("b", 2, 0.2, 10.0),      # a has no temperature
                ("a", 3, np.nan, 12.0), ("b", 3, 0.2, 10.0)])    # a has no reliable wind
    out = data.hot_and_still(h)
    assert out.loc["a", "hours"] == 1 and out.loc["a", "all"] == 100
    assert np.isnan(out.loc["a", "day"])                         # 0-4 h UTC is night: no day data yet
    assert data.hot_and_still(h[h["device_id"] == "a"]).empty    # one sensor cannot compare
    assert data.hot_and_still(h.iloc[0:0]).empty


def test_100_random_networks_match_a_plain_count():
    """The fast version must give the same answer as counting hour by hour, straight from the definition."""
    rng = np.random.default_rng(0)
    for _ in range(100):
        n = rng.integers(2, 5)
        h = hourly([(f"s{d}", k, rng.uniform(0, 2), rng.uniform(10, 13))
                    for d in range(n) for k in range(30) if rng.random() > 0.2])
        out = data.hot_and_still(h)
        for dev in h["device_id"].unique():
            counted = hits = 0
            for r in h[h["device_id"] == dev].itertuples():
                others = h[(h["ts"] == r.ts) & (h["device_id"] != dev)]["temp_c"]
                if len(others):
                    counted += 1
                    hits += r.mean_speed_ms < data.STILL_MS and r.temp_c - others.mean() >= data.HOT_C
            assert out.loc[dev, "hours"] == counted
            assert out.loc[dev, "all"] == pytest.approx(100 * hits / counted)


def test_headline():
    t = pd.DataFrame({"all": [4.0, 31.2], "hours": [24, 168]}, index=["a", "b"])
    assert data.headline(t, {"b": "Passage"}) == "Passage is hot and still 31% of the time."
    assert data.headline(t.assign(hours=23), {}) == "Too early to say: 23 of 24 hours measured."
    assert data.headline(t.assign(all=0.0), {}) == "No spot was hot and still."
    assert data.headline(t.iloc[0:0], {}) == "Waiting for two sensors to compare."


# ---------------------------------------------------------------- network health and export

def test_flag_text():
    assert flag_text(0) == "OK"
    assert flag_text(int(QualityFlag.SPIKE | QualityFlag.LOW_BATTERY)) == "Spike, Low battery"


def test_network_health_states():
    rows = pd.DataFrame([
        dict(device_id="on", ts=NOW - timedelta(minutes=10), battery_v=3.9, flags=0),
        dict(device_id="weak", ts=NOW - timedelta(hours=1), battery_v=3.2, flags=0),
        dict(device_id="gone", ts=NOW - timedelta(days=2), battery_v=3.8, flags=0)])
    h = data.network_health(rows, NOW)
    assert h["status"].to_dict() == {"on": "Online", "weak": "Late", "gone": "Offline"}
    assert h["low_battery"].to_dict() == {"on": False, "weak": True, "gone": False}
    assert h.loc["gone", "age"] == "2 d 0 h ago"
    assert data.attention_items(h, {"gone": "Esplanade"}) == [
        "**weak** is late, last message 1 h ago.", "**weak** has a low battery (3.20 V).",
        "**Esplanade** is offline, last message 2 d 0 h ago."]


def test_hour_of_day_uses_swiss_time():
    c = data.by_hour_of_day(hourly([("a", k, 3.0 if k % 24 == 12 else 2.0, 5.0) for k in range(48)]))
    assert len(c) == 24 and c.set_index("hour")["mean_speed_ms"][13] == 3.0    # 12 UTC = 13 in winter


def test_export_frame():
    df = pd.DataFrame([dict(device_id="a", ts=T0, seq=0, mean_speed_ms=1.0, gust_ms=2.0, mean_dir_deg=90.0,
                            std_speed_ms=0.3, temp_c=5.0, battery_v=3.9, flags=int(QualityFlag.STUCK))])
    out = DataExporter.prepare(df)
    assert not out.loc[0, "usable"] and out.loc[0, "flags_text"] == "Stuck"
    assert isinstance(out.loc[0, "ts"], str)


# ---------------------------------------------------------------- live list

def test_latest_messages_newest_first_with_flagged_rows_kept():
    rows = pd.DataFrame([dict(device_id=d, ts=T0 + pd.Timedelta(minutes=m), mean_speed_ms=0.5, gust_ms=0.9,
                              std_speed_ms=0.1, mean_dir_deg=120.0, temp_c=23.1, battery_v=3.6, flags=f)
                         for d, m, f in [("a", 0, 0), ("a", 10, int(QualityFlag.STUCK)), ("b", 5, 0)]])
    out = data.latest_messages(rows, {"a": "Passage", "b": "Esplanade"})
    assert out["sensor"].tolist() == ["Passage", "Esplanade", "Passage"]
    assert out["problem"].tolist() == ["Stuck", "", ""]
    assert str(out["time"].iloc[0]) == "2026-11-01 01:10:00+01:00"          # Swiss time
    assert len(data.latest_messages(rows, {}, n=2)) == 2
