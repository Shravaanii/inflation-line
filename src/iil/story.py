"""Illustrated, interactive panels. Each panel is a small HTML page (SVG + a little JavaScript)
drawn inside the Streamlit app; Python passes it the numbers as JSON."""
from __future__ import annotations

import json
from string import Template
from pathlib import Path

import streamlit as st

from .theme import BASE_CSS, FONT_CSS

JS_DIR = Path(__file__).parent / "story_js"
HTML_DIR = Path(__file__).parent / "web" / "html"


def _html(name: str) -> str:
    return (HTML_DIR / f"{name}.html").read_text(encoding="utf-8").split("-->", 1)[1].strip()

PANEL_CSS = (Path(__file__).parent / "web" / "css" / "panels.css").read_text(encoding="utf-8")


def _js(*names: str) -> str:
    return "\n".join((JS_DIR / n).read_text(encoding="utf-8") for n in names)


def panel(body: str, data: dict, scripts: list[str], height: int):
    page = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{FONT_CSS}{BASE_CSS}{PANEL_CSS}</style></head>"
            f"<body>{body}<script>const D={json.dumps(data, default=str)};\n{_js('common.js', *scripts)}</script></body></html>")
    st.iframe(page, height=height)


# ------------------------------------------------------------------ panels
def home(chapters: list[tuple[str, str, str, str]]):
    art = (JS_DIR / "home_art.svg").read_text(encoding="utf-8")
    ch = "".join(f'<a class="chap" href="/{u}" target="_top"><div class="i">{i}</div><div class="t">{t}</div>'
                 f'<div class="d">{d}</div></a>' for i, t, d, u in chapters)
    body = Template(_html("home")).substitute(art=art, chapters=ch)
    panel(body, {}, ["home.js"], height=1120)


def ride(data: dict):
    body = _html("ride")
    panel(body, data, ["ride.js"], height=1240)


def needle(data: dict):
    body = _html("needle")
    panel(body, data, ["needle.js"], height=560)


def policy(data: dict):
    body = _html("policy")
    panel(body, data, ["policy.js"], height=430)


def reins(data: dict):
    body = _html("reins")
    panel(body, data, ["reins.js"], height=560)


def market(data: dict):
    body = _html("market")
    panel(body, data, ["market.js"], height=450)


def basket(data: dict):
    body = _html("basket")
    panel(body, data, ["basket.js"], height=1020)


def shocks(data: dict):
    body = _html("shocks")
    panel(body, data, ["shocks.js"], height=data.get("height", 820))


def gold(data: dict):
    body = _html("gold")
    panel(body, data, ["gold.js"], height=1040)


def forecast(data: dict):
    body = _html("forecast")
    panel(body, data, ["forecast.js"], height=600)
