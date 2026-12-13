"""Bise, the dashboard's mascot: a small gust of wind with eyes, named after the north wind of Lake Geneva.

This is the logo at the top of the icon rail (a Streamlit custom component, v2; frontend in bise.js and
bise.css). Bise bobs and blinks and sleeps under a moon at night. A click opens a small chat next to it
with three preset questions about the data, answered at once (data.bise_answers), and, when a Swiss AI
key is set, a box to ask anything: Apertus answers from a summary of the data (bise_chat.py).
The Bise on the map pins is drawn by the map component (hero/hero.js) and reacts to the wind."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import bise_chat, common, data
from uwsn.models import TEMP_FAULT_MASK

_HERE = Path(__file__).parent
_COMPONENT = st.components.v2.component(
    "uwsn_bise",
    html='<button class="bise-logo" type="button"></button>\n',
    css=(_HERE / "bise.css").read_text(),
    js=(_HERE / "bise.js").read_text(),
)


def is_night() -> bool:
    """Between midnight and six, Swiss time. UWSN_NIGHT=1 or 0 forces it, to try the night look by day."""
    forced = os.getenv("UWSN_NIGHT")
    if forced in ("0", "1"):
        return forced == "1"
    return datetime.now(ZoneInfo("Europe/Zurich")).hour < 6


def snapshot() -> dict:
    """Everything Bise talks about, worked out once per refresh: the preset answers, the time of the
    newest message (Swiss time) and the plain-text summary a language model answers from."""
    everything = common.load_measurements(device_ids=None)
    if everything.empty:
        return {"qa": data.bise_answers(pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), {}), "newest": "",
                "summary": "No sensor has sent a message yet."}
    names = common.names(everything["device_id"].unique(), common.load_sensors())
    health = data.network_health(everything, pd.Timestamp.now(tz="UTC"))
    usable = common.load_measurements(None, usable_only=True)
    usable["temp_c"] = usable["temp_c"].where((usable["flags"] & TEMP_FAULT_MASK) == 0)
    recent = usable[usable["ts"] > everything["ts"].max() - pd.Timedelta(days=7)]
    shares = data.hot_and_still(Analyzer(recent).hourly())
    now = usable.sort_values("ts").groupby("device_id").tail(1).set_index("device_id")
    now = now[now.index.isin(health.index[health["status"] != "Offline"])]
    return {"qa": data.bise_answers(now, health, shares, names),
            "newest": everything["ts"].max().tz_convert(data.LOCAL_TZ).strftime("%H:%M"),
            "summary": bise_chat.build_summary(everything, usable, now, health, shares, names, common.SIMULATED)}


@st.fragment(run_every=common.REFRESH_S)          # the answers follow the newest readings
def logo(*, key: str = "bise"):
    snap = snapshot()
    conf = bise_chat.settings()
    chat = st.session_state.setdefault("bise_chat", {"history": [], "reply": None})
    result = _COMPONENT(
        data={"night": is_night(), "qa": snap["qa"], "newest": snap["newest"],
              "llm": conf.model.split("/")[-1] if conf else None, "reply": chat["reply"]},
        key=key, height=52, on_ask_change=lambda: None)

    asked = result.ask                     # {"id", "q"} for one run, when a question is typed
    if asked and conf and (not chat["reply"] or chat["reply"]["id"] != asked["id"]):
        question = str(asked.get("q", ""))[:500]
        try:
            text, ok = bise_chat.ask(question, snap["summary"], chat["history"], conf), True
        except bise_chat.BiseOffline as err:
            text, ok = str(err), False
        if ok:
            chat["history"] = (chat["history"] + [{"role": "user", "content": question},
                                                  {"role": "assistant", "content": text}])[-bise_chat.HISTORY:]
        chat["reply"] = {"id": asked["id"], "text": text, "ok": ok}
        st.rerun(scope="fragment")         # hand the answer to the chat bubble
