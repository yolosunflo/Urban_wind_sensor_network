"""Live: every message as it arrives, newest first. New rows flash orange and keep an orange frame."""
import streamlit as st

from uwsn.dashboard import common, data
from uwsn.dashboard.live_table import live_table

st.title("Live")


@st.fragment(run_every=common.REFRESH_S)        # new messages appear without reloading the page
def live_list():
    rows = common.load_measurements(device_ids=None)
    if rows.empty:
        st.html('<div class="bise-state" role="img" aria-label="Bise, the mascot, looking puzzled"></div>')
        st.info("Waiting for the first message.", icon=":material/hourglass_empty:")
        return
    names = common.names(rows["device_id"].unique(), common.load_sensors())
    st.caption(f"{':orange[**Simulated data.**] ' if common.SIMULATED else ''}"
               "One line per message, newest first. Swiss time. New messages are framed in orange.")
    live_table(data.latest_messages(rows, names))


live_list()
