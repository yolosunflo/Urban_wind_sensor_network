"""Analysis: the charts behind the answer, for chosen sensors and a chosen period."""
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import charts, common, data
from uwsn.models import TEMP_FAULT_MASK

everything = common.require_data()
labels = common.names(sorted(everything["device_id"].unique()), common.load_sensors())
colors = charts.sensor_color_map(labels)

st.title("Analysis")
ids, start, end = common.filter_bar(everything, labels, "an")
df = common.load_measurements(ids, start, end, usable_only=True)      # unreliable readings are left out
if df.empty:
    st.info("No reliable measurements in this period.")
    st.stop()
hourly = Analyzer(df).hourly()
# short periods show every message, longer ones the mean of each hour
series = df.assign(temp_c=df["temp_c"].where((df["flags"] & TEMP_FAULT_MASK) == 0)) \
    if (end - start).days <= 2 else hourly

with st.container(border=True, key="card_series"):
    st.subheader("Wind and temperature", anchor=False)
    st.plotly_chart(charts.wind_and_temperature(series, labels, colors), key="series",
                    alt="Mean wind speed and temperature over time for each sensor")

with st.container(border=True, key="card_hours"):
    st.subheader("Wind through the day", anchor=False)
    st.plotly_chart(charts.hour_of_day(data.by_hour_of_day(hourly), labels, colors), key="hours",
                    alt="Mean wind speed by hour of the day for each sensor")

with st.container(border=True, key="card_roses"):
    st.subheader("Where the wind comes from", anchor=False)
    roses = {d: Analyzer(df).wind_rose(d) for d in ids if (df["device_id"] == d).any()}
    st.plotly_chart(charts.wind_rose_figure(roses, labels, n_cols=min(len(roses), 3)), key="roses",
                    alt="How often the wind comes from each direction, for each sensor")
