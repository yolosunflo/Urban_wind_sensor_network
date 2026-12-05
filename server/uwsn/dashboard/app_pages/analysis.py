"""Analysis: the detailed charts for a chosen set of sensors and period."""
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.config import SETTINGS
from uwsn.dashboard import charts, common, data
from uwsn.models import QualityFlag

everything = common.require_data()
sensors = common.load_sensors()
sites = sensors.set_index("device_id")["site_description"].to_dict() if not sensors.empty else {}
all_ids = sorted(everything["device_id"].unique())

st.title("Analysis")


def options():
    with st.popover("Options", icon=":material/tune:"):
        st.segmented_control(
            "Flagged data", list(common.FLAGGED_MODES), default="Grey out", key="an_flagged",
            help="Windows the server marked as unreliable (spike, stuck sensor, out of range, sensor fault). "
                 "Statistics, maps and wind roses always ignore them.")
        st.segmented_control("Time series resolution", ["10 min", "Hourly"], default="10 min",
                             key="an_resolution", help="Hourly values use usable data only.")
        st.slider("Calm threshold (m/s)", 0.5, 3.0, 1.0, 0.1, key="an_calm",
                  help="Wind below this speed counts as calm: a sign of poor ventilation.")


ids, start_day, end_day = common.filter_bar(everything, sites, "an", extra=options)
st.session_state.pop("focus_sensor", None)          # used once, when coming from the overview card
flagged_mode = common.FLAGGED_MODES[st.session_state.get("an_flagged") or "Grey out"]
resolution = st.session_state.get("an_resolution") or "10 min"
low_wind_ms = st.session_state.get("an_calm", 1.0)

start, end = start_day, common.end_exclusive(end_day)
df_all = common.load_measurements(ids, start, end)
df_ok = common.load_measurements(ids, start, end, usable_only=True)
if df_all.empty:
    st.warning("No measurements for this selection and period.", icon=":material/search_off:")
    st.stop()

availability = Analyzer(df_all).availability()
summary = data.sensor_summary(df_ok, df_all, sensors, list(ids), low_wind_ms)
colors = charts.sensor_color_map(all_ids)
hourly_ok = common.analyse_hourly(df_ok)
labels = {d: common.sensor_label(d, sites) for d in all_ids}

# ---- key numbers of the period
with st.container(horizontal=True, key="kpis"):
    if df_ok.empty:
        st.metric("Mean wind speed", "–", border=True)
    else:
        peak = df_ok.loc[df_ok["gust_ms"].idxmax()]
        temp_ok = df_ok[(df_ok["flags"] & int(QualityFlag.TEMP_FAULT)) == 0]["temp_c"]
        st.metric("Mean wind speed", f"{df_ok['mean_speed_ms'].mean():.1f} m/s", border=True,
                  help="Average over the selected sensors and period, reliable data only.")
        st.metric("Strongest gust", f"{peak['gust_ms']:.1f} m/s", border=True,
                  help=f"Measured by {labels.get(peak['device_id'])} on {peak['ts']:%d %b %Y at %H:%M} UTC.")
        st.metric(f"Calm (< {low_wind_ms:g} m/s)",
                  f"{100 * (df_ok['mean_speed_ms'] < low_wind_ms).mean():.0f}%", border=True,
                  help="Share of 10-minute windows with mean wind below the calm threshold.")
        st.metric("Mean temperature", f"{temp_ok.mean():.1f} °C" if len(temp_ok) else "–", border=True)
    st.metric("Data received", f"{100 * availability.mean():.0f}%", border=True,
              help="Messages received / messages expected, averaged over the selected sensors.")

# ---- time series
with st.container(border=True):
    st.subheader("Time series", anchor=False)
    if resolution == "Hourly":
        lines, flagged = hourly_ok[["device_id", "ts", "mean_speed_ms", "gust_ms", "temp_c"]], {}
        st.caption("Hourly values from reliable data only. Gaps are hours without any.")
    else:
        lines, flagged = data.series_frames(df_all, flagged_mode)
        st.caption({"hide": "Unreliable values are hidden.",
                    "grey": "Unreliable values are shown as grey points.",
                    "show": "All values are shown, including unreliable ones."}[flagged_mode]
                   + " Lines break where messages are missing. Drag to zoom, double-click to reset.")
    st.plotly_chart(charts.timeseries_figure(lines, flagged, colors), key="timeseries",
                    alt="Mean wind speed, gust and temperature over time for each selected sensor")

# ---- daily patterns
with st.container(border=True):
    st.subheader("Daily patterns", anchor=False)
    view = st.segmented_control("View", ["Daily cycle", "Daily average", "Hour × day"], default="Daily cycle",
                                key="an_trend_view", label_visibility="collapsed")
    if hourly_ok["mean_speed_ms"].notna().sum() == 0:
        st.info("No reliable wind data in this period.", icon=":material/air:")
    elif view == "Daily average":
        st.caption("Average speed of each day (local time). The dotted line is the mean of all selected sensors.")
        st.plotly_chart(charts.daily_mean_figure(data.daily_mean(hourly_ok), colors), key="daily_mean",
                        alt="Mean wind speed per day for each selected sensor and for the network")
    elif view == "Hour × day":
        st.caption("Network mean speed for every hour of every day: when it is windy or calm, "
                   "and how that changes from day to day.")
        st.plotly_chart(charts.hour_by_day_figure(data.hour_by_day(hourly_ok)), key="hour_by_day",
                        alt="Heatmap of network mean wind speed by hour of day and day")
    else:
        st.caption("Average speed at each hour of the day over the whole period (local time): "
                   "the typical daily pattern at each spot.")
        st.plotly_chart(charts.daily_cycle_figure(data.daily_cycle(hourly_ok), colors), key="daily_cycle",
                        alt="Mean wind speed by hour of day for each selected sensor")

# ---- wind roses + map replay side by side
rose_col, replay_col = st.columns(2, gap="medium")
with rose_col, st.container(border=True, height="stretch"):
    st.subheader("Wind roses", anchor=False)
    st.caption("How often the wind comes from each direction, split by speed. Same scale for every rose.")
    analyzer = Analyzer(df_ok)
    roses = {d: analyzer.wind_rose(d) for d in ids if (df_ok["device_id"] == d).any()}
    if roses:
        st.plotly_chart(charts.wind_rose_figure(roses, labels, n_cols=min(len(roses), 2)), key="roses",
                        alt="Wind rose of each selected sensor: frequency of wind direction by speed class")
    else:
        st.info("No reliable wind data in this period.", icon=":material/air:")

with replay_col, st.container(border=True, height="stretch"):
    st.subheader("Map replay", anchor=False)
    steps, step_h = data.map_steps(hourly_ok)
    positions = summary[["site", "lat", "lon"]]
    if steps.empty or not positions["lat"].notna().any():
        st.info("No reliable wind data or sensor positions in this period.", icon=":material/air:")
    else:
        st.caption(f"Press Play or drag the slider. Each step is a {step_h}-hour average; "
                   "colour = mean speed, arrow = where the wind blows to.")
        st.plotly_chart(charts.sensor_map_animated(steps, positions, step_h, dark=common.dark_theme()),
                        config={"displayModeBar": False}, key="map_time",
                        alt="Map of the selected sensors that changes with a time slider")

# ---- sensor comparison
with st.container(border=True):
    st.subheader("Sensor comparison", anchor=False)
    comp = summary.reset_index().assign(
        sensor=lambda x: x["device_id"].map(labels), low_wind=lambda x: 100 * x["low_wind"],
        availability=lambda x: 100 * x["availability"], usable_share=lambda x: 100 * x["usable_share"])
    st.dataframe(
        comp[["sensor", "mean_speed", "max_gust", "direction", "low_wind", "mean_temp",
              "wind_temp_corr", "availability", "usable_share"]],
        hide_index=True,
        alt="Per-sensor comparison of wind speed, gusts, calm share, temperature, availability and data quality",
        column_config={
            "sensor": st.column_config.TextColumn("Sensor", width=200),
            "mean_speed": st.column_config.NumberColumn("Mean speed", format="%.2f m/s"),
            "max_gust": st.column_config.NumberColumn("Max gust", format="%.1f m/s"),
            "direction": st.column_config.NumberColumn(
                "Prevailing from", format="%.0f°", help="Vector-averaged direction the wind comes from."),
            "low_wind": st.column_config.ProgressColumn(
                f"Calm (< {low_wind_ms:g} m/s)", format="%.0f%%", min_value=0, max_value=100),
            "mean_temp": st.column_config.NumberColumn("Mean temp.", format="%.1f °C"),
            "wind_temp_corr": st.column_config.NumberColumn(
                "Wind–temp. corr.", format="%.2f",
                help="Negative: windier periods are cooler, so ventilation helps."),
            "availability": st.column_config.ProgressColumn(
                "Received", format="%.0f%%", min_value=0, max_value=100),
            "usable_share": st.column_config.ProgressColumn(
                "Usable data", format="%.0f%%", min_value=0, max_value=100,
                help="Share of received windows without an unreliable-data flag."),
        })

# ---- network health
with st.container(border=True):
    st.subheader("Network health", anchor=False)
    health = data.network_health(everything, sensors, list(ids), availability)
    table = health.assign(sensor=health["device_id"].map(labels), availability=100 * health["availability"])[
        ["sensor", "status", "last_seen_text", "battery_v", "availability", "calibration"]]
    status_colors = {"Online": "#059669", "Delayed": "#D97706", "Offline": "#DC2626", "No data": "#64748B"}
    styled = (table.style
              .map(lambda v: f"color: {status_colors.get(v, 'inherit')}; font-weight: 600", subset=["status"])
              .map(lambda v: "color: #DC2626; font-weight: 600" if v == "Due" else "", subset=["calibration"]))
    st.dataframe(
        styled, hide_index=True, height="content",
        alt="Network health per sensor: status, last message, battery, availability and calibration",
        column_config={
            "sensor": st.column_config.TextColumn("Sensor", width=200),
            "status": st.column_config.TextColumn("Status", width="small"),
            "last_seen_text": st.column_config.TextColumn("Last seen", width="small"),
            "battery_v": st.column_config.ProgressColumn(
                "Battery", format="%.2f V", min_value=3.0, max_value=4.2, width="small",
                help=f"Last reported voltage. Low below {SETTINGS.low_battery_v} V."),
            "availability": st.column_config.ProgressColumn(
                "Received", format="%.0f%%", min_value=0, max_value=100, width="small",
                help="Messages received / expected in the selected period."),
            "calibration": st.column_config.TextColumn(
                "Calibration", width="small",
                help=f"Due when the node reports it, or {SETTINGS.recalibration_days} days after installation."),
        })
