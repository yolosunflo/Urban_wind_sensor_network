"""Bise answers free questions with a language model: Apertus, the Swiss AI model, through the
Swiss AI platform at CSCS (serving.swissai.svc.cscs.ch, where the student API key comes from).

How it works: the dashboard writes a short, plain-text summary of the data (latest reading of every
spot, the last 24 hours, hot and still, sensor health), and the model answers the question from that
summary only. The model never touches the database, so it cannot read anything else.

The API key lives in server/.streamlit/secrets.toml (git-ignored, see secrets.example.toml) or in the
SWISSAI_API_KEY environment variable. Without a key, Bise only answers its three preset questions."""
from __future__ import annotations

import os
from dataclasses import dataclass

import pandas as pd
import requests

from uwsn.config import SETTINGS
from uwsn.dashboard import data

DEFAULT_BASE_URL = "https://api.swissai.svc.cscs.ch/v1"      # Swiss AI platform, OpenAI-compatible
DEFAULT_MODEL = "CSCS-Inference/swiss-ai/Apertus-v1.5-70B"
TIMEOUT_S = 45
HISTORY = 6                                                # earlier messages sent along, for follow-ups

SYSTEM = """You are Bise, the friendly mascot of a campus wind dashboard at EPFL, named after the north \
wind of Lake Geneva. Small wind sensors hang at a few spots on campus; the team wants to know which spots \
are hot and still (little wind and warmer than the others), because those are uncomfortable in summer.

Answer the user's question using ONLY the data below. Rules:
- Two to four short sentences, plain text, no lists, no markdown.
- Give numbers with their units, rounded as in the data. Never invent a number, a spot or a time.
- If the data cannot answer the question, say so in one sentence and say what you can tell instead.
- Wind speed is in m/s; direction is where the wind comes FROM. "Still" means below {still} m/s, \
"hot" means at least {hot} °C warmer than the other spots.
- Reply in the SAME language as the user's latest question (French question: French answer; German: German), even if the data and earlier messages are in English. Use British spelling in English.
- Be warm and a little playful, but the numbers come first.

DATA
{summary}"""


@dataclass
class Settings:
    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL


class BiseOffline(RuntimeError):
    """The model could not be reached; the message is safe to show to the user."""


def _secrets() -> dict:
    """The [swissai] table of .streamlit/secrets.toml, empty if there is none."""
    try:
        import streamlit as st
        return dict(st.secrets.get("swissai", {}))
    except Exception:                       # no secrets.toml at all: fine, try the environment
        return {}


def settings() -> Settings | None:
    """From st.secrets [swissai] or the environment. None if no key is set."""
    conf = _secrets()
    key = conf.get("api_key") or os.getenv("SWISSAI_API_KEY")
    if not key or key.startswith("paste "):
        return None
    return Settings(key, conf.get("base_url") or os.getenv("SWISSAI_BASE_URL") or DEFAULT_BASE_URL,
                    conf.get("model") or os.getenv("SWISSAI_MODEL") or DEFAULT_MODEL)


# ---------------------------------------------------------------- what the model gets to see

def _f(v, fmt="{:.1f}", none="no value"):
    return none if pd.isna(v) else fmt.format(v)


def build_summary(everything: pd.DataFrame, usable: pd.DataFrame, now: pd.DataFrame, health: pd.DataFrame,
                  shares: pd.DataFrame, names: dict[str, str], simulated: bool) -> str:
    """Plain-text facts for the model. Pure pandas, so it is tested without a model or Streamlit."""
    from uwsn.dashboard.common import compass

    if everything.empty:
        return "No sensor has sent a message yet."
    local = lambda t: t.tz_convert(data.LOCAL_TZ).strftime("%a %d %b %H:%M")      # noqa: E731
    newest = everything["ts"].max()
    lines = [f"Time of the newest message: {local(newest)} (Swiss time).",
             f"Data covers {local(everything['ts'].min())} to {local(newest)}."]
    if simulated:
        lines.append("Note: this is SIMULATED data for a demo, not real measurements.")

    lines.append("\nLATEST READING PER SPOT (only spots still sending)")
    warmer = data.warmer_than_others(now["temp_c"]) if len(now) > 1 else pd.Series(dtype=float)
    for dev, r in now.sort_values("mean_speed_ms", ascending=False).iterrows():
        w = warmer.get(dev, float("nan"))
        lines.append(f"- {names.get(dev, dev)}: wind {_f(r['mean_speed_ms'])} m/s from the "
                     f"{compass(r['mean_dir_deg'])} ({_f(r['mean_dir_deg'], '{:.0f}')}°), gusts "
                     f"{_f(r['gust_ms'])} m/s, {_f(r['temp_c'])} °C ({_f(w, '{:+.1f}')} °C vs the other spots), "
                     f"verdict: {data.verdict(r['mean_speed_ms'], w)}.")

    day = usable[usable["ts"] > newest - pd.Timedelta(hours=24)]
    if not day.empty:
        lines.append("\nLAST 24 HOURS PER SPOT")
        for dev, g in day.groupby("device_id"):
            calm = 100 * (g["mean_speed_ms"] < data.STILL_MS).mean()
            top = g.loc[g["gust_ms"].idxmax()] if g["gust_ms"].notna().any() else None
            lines.append(f"- {names.get(dev, dev)}: mean wind {_f(g['mean_speed_ms'].mean())} m/s, "
                         f"still {calm:.0f}% of the time, strongest gust {_f(g['gust_ms'].max())} m/s"
                         + (f" at {local(top['ts'])}" if top is not None else "")
                         + f", temperature {_f(g['temp_c'].min())} to {_f(g['temp_c'].max())} °C "
                         f"(mean {_f(g['temp_c'].mean())}).")

    if not shares.empty:
        lines.append(f"\nHOT AND STILL, LAST 7 DAYS (share of hours; day = 6 to 22 h)")
        for dev, s in shares.sort_values("all", ascending=False).iterrows():
            lines.append(f"- {names.get(dev, dev)}: {_f(s['all'], '{:.0f}')}% of all hours, "
                         f"{_f(s['day'], '{:.0f}')}% by day, {_f(s['night'], '{:.0f}')}% by night "
                         f"({int(s['hours'])} hours compared).")

    lines.append("\nSENSOR HEALTH")
    for dev, h in health.iterrows():
        battery = (f", battery {_f(h['battery_v'], '{:.2f}')} V{' (LOW)' if h['low_battery'] else ''}"
                   if SETTINGS.battery_monitoring else "")
        lines.append(f"- {names.get(dev, dev)}: {h['status'].lower()}, last message {h['age']}{battery}.")
    return "\n".join(lines)


# ---------------------------------------------------------------- the call

def ask(question: str, summary: str, history: list[dict], conf: Settings) -> str:
    """One answer from the model. Raises BiseOffline with a friendly message when it fails."""
    messages = [{"role": "system", "content": SYSTEM.format(summary=summary, still=data.STILL_MS, hot=data.HOT_C)},
                *history[-HISTORY:], {"role": "user", "content": question.strip()[:500]}]
    try:
        r = requests.post(f"{conf.base_url.rstrip('/')}/chat/completions", timeout=TIMEOUT_S,
                          headers={"Authorization": f"Bearer {conf.api_key}"},
                          json={"model": conf.model, "messages": messages, "temperature": 0.3, "max_tokens": 350})
    except requests.RequestException:
        raise BiseOffline("I can't reach my brain at CSCS right now. Try one of the questions above.") from None
    if r.status_code in (401, 403):
        raise BiseOffline("My API key was refused. Check the key in server/.streamlit/secrets.toml.")
    if r.status_code == 404:
        raise BiseOffline(f"The model {conf.model} was not found. Set another one in secrets.toml.")
    if r.status_code == 429:
        raise BiseOffline("I've answered a lot of questions: the token limit is reached for now.")
    if not r.ok:
        raise BiseOffline(f"My brain at CSCS answered with an error ({r.status_code}). Try again in a moment.")
    try:
        text = r.json()["choices"][0]["message"]["content"].strip()
    except (ValueError, KeyError, IndexError):
        raise BiseOffline("I got a muddled answer back. Try asking again.") from None
    return text or "Hmm, I have nothing to say about that. Try asking another way."
