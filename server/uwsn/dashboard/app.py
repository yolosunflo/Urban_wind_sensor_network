"""Campus wind dashboard: entry point with the icon rail on the left.

    cd server
    python scripts/seed_fake_data.py --db fake.sqlite   # once: fake data, if you have no real sensors yet
    UWSN_MODE=fake streamlit run uwsn/dashboard/app.py

Pages live in uwsn/dashboard/app_pages/, what they share in common.py, the page styling in style.css.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))      # so "import uwsn" works

import streamlit as st                                             # noqa: E402

st.set_page_config(page_title="Campus wind", page_icon=":material/air:", layout="wide")
st.html(f"<style>{(Path(__file__).parent / 'style.css').read_text()}</style>")

HERE = Path(__file__).parent
PAGES = [
    st.Page(HERE / "app_pages/overview.py", title="Overview", icon=":material/map:", default=True),
    st.Page(HERE / "app_pages/analysis.py", title="Analysis", icon=":material/monitoring:"),
    st.Page(HERE / "app_pages/data.py", title="Data", icon=":material/download:"),
]
current = st.navigation(PAGES, position="hidden")

with st.container(horizontal=True, gap="large", key="frame"):
    with st.container(key="rail", width=56, gap="small"):
        st.html('<div class="logo" role="img" aria-label="Campus wind"></div>')
        for page in PAGES:
            here = page.title == current.title
            if st.button(page.icon, key=f"nav_{page.title.lower()}", help=page.title,
                         type="primary" if here else "secondary") and not here:
                st.switch_page(page)
    with st.container(key="main"):
        current.run()
