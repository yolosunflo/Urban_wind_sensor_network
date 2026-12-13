"""Bise's three answers, worked out from small hand-made tables."""
import pandas as pd

from uwsn.dashboard import data

NAMES = {"a": "Esplanade", "b": "Passage", "c": "Rooftop"}


def health(battery=(3.9, 3.88, 3.86), status=("Online",) * 3):
    return pd.DataFrame({"status": list(status), "age": ["just now"] * 3, "battery_v": list(battery),
                         "low_battery": [v < 3.5 for v in battery]}, index=["a", "b", "c"])


def now(speeds, temps=(20.0, 20.0, 20.0)):
    return pd.DataFrame({"mean_speed_ms": speeds, "gust_ms": [s * 1.6 for s in speeds],
                         "mean_dir_deg": [225.0] * 3, "temp_c": list(temps)}, index=["a", "b", "c"])


def test_windiest_and_calmest():
    windy, _, _ = data.bise_answers(now([1.2, 0.4, 3.0]), health(), pd.DataFrame(), NAMES)
    assert windy["a"].startswith("Rooftop is the windiest: 3.0 m/s from the SW, with gusts up to 4.8 m/s.")
    assert "calmest is Passage, at 0.4 m/s" in windy["a"]


def test_sit_prefers_the_warm_still_spot():
    _, sit, _ = data.bise_answers(now([0.5, 0.6, 3.0], temps=(20.0, 22.0, 19.0)), health(), pd.DataFrame(), NAMES)
    assert sit["a"].startswith("Try Passage") and "°C warmer" in sit["a"]


def test_sit_when_nowhere_is_still():
    _, sit, _ = data.bise_answers(now([2.0, 1.5, 3.0]), health(), pd.DataFrame(), NAMES)
    assert sit["a"].startswith("Nowhere is really still right now. The most sheltered spot is Passage")


def test_sensors_ok_and_not_ok():
    assert data.bise_answers(now([1, 1, 1]), health(), pd.DataFrame(), NAMES)[2]["a"].startswith("Yes. All 3")
    bad = data.bise_answers(now([1, 1, 1]), health(battery=(3.9, 3.2, 3.9)), pd.DataFrame(), NAMES)[2]["a"]
    assert bad.startswith("Not quite.") and "Passage has a low battery (3.20 V)" in bad and "**" not in bad


def test_no_data_at_all():
    qa = data.bise_answers(pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), {})
    assert [x["q"] for x in qa] == data.BISE_QUESTIONS and all(x["a"] for x in qa)
