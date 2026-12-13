"""Analysis: the charts behind the answer, for chosen sensors and a chosen period. At the top, a few
headline numbers; then one card per chart, each with a small Bise that explains it (insights.py)."""
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import charts, common, data, insights, mascot
from uwsn.models import TEMP_FAULT_MASK

everything = common.require_data()
labels = common.names(sorted(everything["device_id"].unique()), common.load_sensors())
dark = common.is_dark()
colors = charts.sensor_color_map(labels, dark)

st.title("Analysis")
ids, start, end = common.filter_bar(everything, labels)
df = common.load_measurements(ids, start, end, usable_only=True)      # unreliable readings are left out
if df.empty:
    st.info("No reliable measurements in this period.")
    st.stop()
hourly = Analyzer(df).hourly()
# short periods show every message, longer ones the mean of each hour
series = df.assign(temp_c=df["temp_c"].where((df["flags"] & TEMP_FAULT_MASK) == 0)) \
    if (end - start).days <= 2 else hourly


def card_header(key: str, title: str, text: dict) -> None:
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.subheader(title, anchor=False)
        mascot.guide(key, title, text)


with st.container(horizontal=True, gap="medium", key="glance"):
    for tile in insights.glance(df, labels):
        with st.container(border=True, key=f"tile_{tile['label'].lower().replace(' ', '_')}"):
            st.html(f'<div class="tile"><p class="tile-label">{tile["label"]}</p>'
                    f'<p class="tile-value">{tile["value"]}</p>'
                    f'<p class="tile-spot">{tile["spot"]}</p><p class="tile-note">{tile["note"]}</p></div>')

with st.container(border=True, key="card_wind"):
    card_header("wind", "Wind over time", insights.wind_over_time(series, labels))
    st.plotly_chart(charts.wind_over_time(series, labels, colors, dark), key="wind",
                    alt="Mean wind speed over time for each sensor, over calm, breezy and windy bands",
                    config={"displayModeBar": False})

with st.container(border=True, key="card_hours"):
    card_header("hours", "A typical day", insights.hour_of_day(data.by_hour_of_day(hourly), labels))
    st.plotly_chart(charts.hour_of_day(data.by_hour_of_day(hourly), labels, colors, dark), key="hours",
                    alt="Mean wind speed by hour of the day for each sensor", config={"displayModeBar": False})

with st.container(border=True, key="card_temp"):
    card_header("temp", "Temperature", insights.temperature(series, labels))
    st.plotly_chart(charts.temperature(series, labels, colors, dark), key="temp",
                    alt="Air temperature over time for each sensor", config={"displayModeBar": False})

with st.container(border=True, key="card_roses"):
    roses = {d: Analyzer(df).wind_rose(d) for d in ids if (df["device_id"] == d).any()}
    card_header("roses", "Where the wind comes from", insights.wind_rose(roses, labels, dark))
    st.plotly_chart(charts.wind_rose_figure(roses, labels, n_cols=min(len(roses), 3), dark=dark), key="roses",
                    alt="How often the wind comes from each direction, for each sensor",
                    config={"displayModeBar": False})
