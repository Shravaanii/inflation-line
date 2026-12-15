"""Look and feel: cream paper, deep red, ink black, bold serif headlines, piggy-bank navigation."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

PAPER, INK, RED, RED2, MUTED, RULE = "#FAF7F2", "#1B1B1B", "#BC002D", "#A8001F", "#5E5850", "#E5DED2"
YELLOW, GREEN, BLUE, ROPE = "#F2C230", "#2F7D4F", "#2B6CB0", "#8A6A3B"

CSS_DIR = Path(__file__).parent / "web" / "css"


def _css(name: str) -> str:
    return (CSS_DIR / name).read_text(encoding="utf-8")


FONT_CSS = _css("fonts.css")
BASE_CSS = _css("base.css")   # shared by the main page and every illustrated panel

PIG = ('<svg class="pig" viewBox="0 0 44 36" aria-hidden="true"><circle class="coin" cx="22" cy="6" r="5"/>'
       '<path class="body" d="M8 22c0-7 7-11 15-11 6 0 10 2 12.5 5l3.5-.5c1.2 0 1.6 1 1.4 2l-.6 3.2c-.2.8-.9 1.3-1.7 '
       '1.3h-1.4c-.8 2.6-2.6 4.6-5 5.8l.3 3.2h-4.6l-.5-2.2c-1.5.2-3.2.2-4.8 0l-.5 2.2h-4.6l.3-3.6C11 27.2 8 25.2 8 22z"/>'
       '<path class="ear" d="M16 13.2l-1.2-4.4 5 2.4z"/><rect class="slot" x="19" y="13.6" width="8" height="2" rx="1"/>'
       '<circle class="eye" cx="31.5" cy="18.5" r="1.3"/><path class="tail" d="M8.2 21c-3 .4-4-2.6-1.6-3.4" fill="none"/></svg>')

PAGE_CSS = "<style>" + FONT_CSS + BASE_CSS + _css("app.css") + _css("pages.css") + "</style>"

NAV = [  # (page key, label, url)
    ("home", "Home", ""), ("ride", "The ride", "ride"), ("basket", "The basket", "basket"),
    ("shocks", "The shocks", "shocks"), ("needle", "The needle", "needle"), ("reins", "The reins", "reins"),
    ("gold", "Gold", "gold"), ("world", "The world", "world"), ("next", "Next stop", "next-stop"),
    ("yours", "Your inflation", "your-inflation"), ("tools", "Toolkit", "toolkit"), ("ask", "Ask", "ask"),
    ("news", "Newsroom", "newsroom"),
]


def setup():
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def nav(current: str, hide: set[str] = frozenset()):
    items = "".join(
        f'<a class="stop{" on" if k == current else ""}" href="/{u}" target="_self">{PIG}<span>{lbl}</span></a>'
        for k, lbl, u in NAV if k not in hide)
    st.markdown(f'<div class="iln-nav"><div class="iln-in"><a class="iln-logo" href="/" target="_self"><b>IL</b>'
                f'<span>INFLATION LINE</span></a><div class="track"><div class="stops">{items}</div></div></div></div>',
                unsafe_allow_html=True)


def header(index: int | None, label: str, title: str, text: str = ""):
    idx = f'<span class="board">Index {index:02d}</span>' if index is not None else ""
    st.markdown(f'<div class="sth" style="margin-top:22px">{idx}<span class="label">{label}</span></div>'
                f'<div class="h2">{title}</div>' + (f'<p class="body">{text}</p>' if text else ""),
                unsafe_allow_html=True)


def foot(left: str, right: str):
    st.markdown(f'<div class="foot"><span>{left}</span><span>{right}</span></div>', unsafe_allow_html=True)
