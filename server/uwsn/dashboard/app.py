"""Campus wind dashboard: entry point with the icon rail on the left.

    cd server
    python scripts/seed_fake_data.py --db fake.sqlite   # once: fake data, if you have no real sensors yet
    UWSN_MODE=fake streamlit run uwsn/dashboard/app.py

Pages live in uwsn/dashboard/app_pages/, what they share in common.py, the page styling in style.css.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # so "import uwsn" works

import streamlit as st                                             # noqa: E402

from uwsn.dashboard import common, mascot, theme_toggle            # noqa: E402

st.set_page_config(page_title="Campus wind", page_icon=mascot.icon(), layout="wide")
st.html(f"<style>{(Path(__file__).parent / 'style.css').read_text()}</style>")
if common.is_dark():                           # the dark twin: same mesh, grain and orange, on warm black
    st.html(f"<style>{(Path(__file__).parent / 'dark.css').read_text()}</style>")

HERE = Path(__file__).parent
PAGES = [
    st.Page(HERE / "app_pages/overview.py", title="Overview", icon=":material/map:", default=True),
    st.Page(HERE / "app_pages/live.py", title="Live", icon=":material/sensors:"),
    st.Page(HERE / "app_pages/analysis.py", title="Analysis", icon=":material/monitoring:"),
    st.Page(HERE / "app_pages/data.py", title="Data", icon=":material/download:"),
]
current = st.navigation(PAGES, position="hidden")


if st.session_state.get("present"):          # the status lines and the photo button step aside
    st.html("<style>.st-key-status, .st-key-photos { display: none !important; }</style>")
with st.container(horizontal=True, gap="large", key="frame"):
    with st.container(key="rail", width=56, gap="small"):
        mascot.logo()
        for page in PAGES:
            here = page.title == current.title
            if st.button(page.icon, key=f"nav_{page.title.lower()}", help=page.title,
                         type="primary" if here else "secondary") and not here:
                common.switch_page(page)
        present = st.session_state.get("present", False)
        if st.button(":material/slideshow:", key="nav_present", type="primary" if present else "secondary",
                     help="Presentation view: the campus map full screen (Esc leaves it)"):
            st.session_state.present = not present
            if not present:                      # a new number plays the intro once, on the Overview map
                st.session_state.present_intro = time.time_ns() // 1_000_000   # unique, even after a reload
                if current.title != "Overview":
                    common.switch_page(PAGES[0])
            st.rerun()
        theme_toggle.toggle(["/" + p.url_path for p in PAGES])
    with st.container(key="main"):
        current.run()
