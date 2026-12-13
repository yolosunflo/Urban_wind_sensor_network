"""The summary Bise's language model answers from, and the call, without a real model."""
import pandas as pd
import pytest

from uwsn.dashboard import bise_chat, data

NAMES = {"a": "Esplanade", "b": "Passage"}


def frames():
    ts = pd.date_range("2026-12-13 10:00", periods=6, freq="10min", tz="UTC")
    rows = [{"device_id": d, "ts": t, "mean_speed_ms": s, "gust_ms": s * 1.5, "mean_dir_deg": 225.0,
             "temp_c": tc, "battery_v": 3.9, "flags": 0}
            for d, s, tc in (("a", 2.0, 19.0), ("b", 0.5, 21.0)) for t in ts]
    everything = pd.DataFrame(rows)
    now = everything.groupby("device_id").tail(1).set_index("device_id")
    health = data.network_health(everything, ts[-1].to_pydatetime())
    return everything, now, health


def test_summary_has_the_numbers_the_model_may_use():
    everything, now, health = frames()
    text = bise_chat.build_summary(everything, everything, now, health, pd.DataFrame(), NAMES, simulated=True)
    assert "SIMULATED" in text
    assert "Esplanade: wind 2.0 m/s from the SW (225°), gusts 3.0 m/s, 19.0 °C (-2.0 °C vs the other spots)" in text
    assert "Passage: mean wind 0.5 m/s, still 100% of the time" in text
    assert "Passage: online" in text and "battery 3.90 V" in text


def test_no_key_no_chat(monkeypatch):
    monkeypatch.delenv("SWISSAI_API_KEY", raising=False)
    monkeypatch.setattr(bise_chat, "_secrets", lambda: {})
    assert bise_chat.settings() is None
    monkeypatch.setattr(bise_chat, "_secrets", lambda: {"api_key": "paste your key here"})
    assert bise_chat.settings() is None


def test_refused_key_gives_a_friendly_message(monkeypatch):
    class R:
        status_code, ok = 401, False
    monkeypatch.setattr(bise_chat.requests, "post", lambda *a, **k: R())
    with pytest.raises(bise_chat.BiseOffline, match="API key was refused"):
        bise_chat.ask("Where is it windy?", "facts", [], bise_chat.Settings("k"))


def test_answer_and_history_are_sent(monkeypatch):
    sent = {}

    class R:
        status_code, ok = 200, True
        def json(self):
            return {"choices": [{"message": {"content": " Passage is calm. "}}]}

    def post(url, **kw):
        sent.update(url=url, **kw)
        return R()
    monkeypatch.setattr(bise_chat.requests, "post", post)
    history = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    assert bise_chat.ask("Calm?", "FACTS", history, bise_chat.Settings("k")) == "Passage is calm."
    assert sent["url"] == "https://api.swissai.svc.cscs.ch/v1/chat/completions"
    msgs = sent["json"]["messages"]
    assert "FACTS" in msgs[0]["content"] and msgs[1:3] == history and msgs[-1]["content"] == "Calm?"
