"""Inflation Line: an interactive data story about India's prices.

Run locally:  streamlit run streamlit_app.py
The app reads outputs/inflation.duckdb (read-only). Build it first with: python run_pipeline.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from iil import pages, theme  # noqa: E402
from iil.appdata import db_ready, has_table  # noqa: E402

st.set_page_config(page_title="Inflation Line · India's prices, 2014–2025", page_icon="🐷", layout="wide",
                   initial_sidebar_state="collapsed")
theme.setup()

if not db_ready():
    st.error("No database found. Run `python run_pipeline.py` first.")
    st.stop()

HIDE = set() if has_table("global_latest") else {"world"}


def page(key, fn, title, url, default=False):
    def run():
        theme.nav(key, HIDE)
        fn()
    run.__name__ = f"page_{key}"
    return st.Page(run, title=title, url_path=url, default=default)


nav = [
    page("home", lambda: pages.home(HIDE), "Home", "home", default=True),
    page("ride", pages.ride, "The ride", "ride"),
    page("basket", pages.basket, "The basket", "basket"),
    page("shocks", pages.shocks, "The shocks", "shocks"),
    page("needle", pages.needle, "The needle", "needle"),
    page("reins", pages.reins, "The reins", "reins"),
    page("gold", pages.gold, "Gold", "gold"),
    page("world", pages.world, "The world", "world"),
    page("next", pages.next_stop, "Next stop", "next-stop"),
    page("yours", pages.your_inflation, "Your inflation", "your-inflation"),
    page("tools", pages.toolkit, "Toolkit", "toolkit"),
    page("ask", pages.ask, "Ask", "ask"),
    page("news", pages.newsroom, "Newsroom", "newsroom"),
]
st.navigation(nav, position="hidden").run()
