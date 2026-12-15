"""Look and feel: cream paper, deep red, ink black, bold serif headlines, piggy-bank navigation."""
from __future__ import annotations

import streamlit as st

PAPER, INK, RED, RED2, MUTED, RULE = "#FAF7F2", "#1B1B1B", "#BC002D", "#A8001F", "#5E5850", "#E5DED2"
YELLOW, GREEN, BLUE, ROPE = "#F2C230", "#2F7D4F", "#2B6CB0", "#8A6A3B"

FONT_CSS = """
@font-face{font-family:'Inter';font-style:normal;font-weight:100 900;font-display:swap;src:url(/app/static/fonts/7.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;}
@font-face{font-family:'Inter';font-style:normal;font-weight:100 900;font-display:swap;src:url(/app/static/fonts/6.woff2) format('woff2');unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF;}
@font-face{font-family:'Noto Serif Display';font-style:normal;font-weight:100 900;font-display:swap;src:url(/app/static/fonts/14.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;}
"""

# Shared by the main page and every illustrated panel.
BASE_CSS = f"""
:root{{--paper:{PAPER};--ink:{INK};--red:{RED};--red2:{RED2};--muted:{MUTED};--rule:{RULE};--yellow:{YELLOW};--green:{GREEN};--rope:{ROPE}}}
.serif{{font-family:'Noto Serif Display',Georgia,serif}}
.kick{{display:flex;justify-content:space-between;font-size:13px;font-weight:700;letter-spacing:3px;text-transform:uppercase;color:var(--red2)}}
.h1{{font-family:'Noto Serif Display',Georgia,serif;font-weight:900;font-size:clamp(44px,6vw,84px);line-height:.98;margin:16px 0 20px;letter-spacing:-1px;color:var(--ink)}}
.h2{{font-family:'Noto Serif Display',Georgia,serif;font-weight:900;font-size:clamp(32px,3.8vw,50px);line-height:1.03;margin:10px 0 12px;color:var(--ink)}}
.body{{font-size:18px;line-height:1.6;max-width:640px;margin:0 0 14px;color:var(--ink)}}
.label{{font-size:12px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:var(--muted)}}
.board{{display:inline-block;background:var(--ink);color:var(--yellow);font-weight:700;padding:7px 12px;border-radius:4px;letter-spacing:2px;font-size:13px;text-transform:uppercase}}
.sth{{display:flex;align-items:center;gap:14px;margin-bottom:4px}}
.big{{font-family:'Noto Serif Display',Georgia,serif;font-weight:900;font-size:clamp(64px,8vw,110px);line-height:.9;color:var(--ink)}}
.big small{{font-size:.33em}}
.say{{background:#fff;border:2px solid var(--ink);border-radius:12px;padding:14px 16px;font-weight:700;font-size:16px;line-height:1.4;max-width:560px;color:var(--ink)}}
.foot{{display:flex;justify-content:space-between;gap:20px;font-size:12px;color:var(--muted);border-top:1px solid var(--rule);padding-top:14px;margin-top:26px}}
.btn{{display:inline-block;padding:14px 22px;border:2.5px solid var(--ink);border-radius:999px;font-weight:700;font-size:14px;letter-spacing:1px;text-transform:uppercase;text-decoration:none!important;color:var(--ink)!important;margin-right:10px;transition:all .2s;background:transparent}}
.btn.solid{{background:var(--ink);color:var(--paper)!important}} .btn:hover{{transform:translateY(-2px);box-shadow:0 6px 0 var(--ink)}}
.pop{{position:absolute;z-index:20;width:290px;background:#fff;border:2.5px solid var(--ink);border-radius:12px;padding:14px 16px;box-shadow:6px 6px 0 var(--ink);pointer-events:none;opacity:0;transform:translateY(8px) scale(.97);transition:opacity .18s,transform .18s}}
.pop.show{{opacity:1;transform:none}}
.pop .k{{font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:var(--red2)}}
.pop .v{{font-family:'Noto Serif Display',Georgia,serif;font-weight:900;font-size:34px;line-height:1;margin:6px 0 6px}}
.pop .r{{font-size:13.5px;line-height:1.45;color:#333;margin-top:4px}} .pop .r b{{color:var(--ink)}}
.hint{{display:inline-flex;align-items:center;gap:8px;font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:var(--red2);margin-top:10px}}
.hint:before{{content:"";width:9px;height:9px;border-radius:50%;background:var(--red);animation:ping 1.4s infinite}}
@keyframes ping{{0%{{box-shadow:0 0 0 0 rgba(188,0,45,.5)}}100%{{box-shadow:0 0 0 12px rgba(188,0,45,0)}}}}
.grab{{cursor:grab}} .grab:active{{cursor:grabbing}}
"""

PIG = ('<svg class="pig" viewBox="0 0 44 36" aria-hidden="true"><circle class="coin" cx="22" cy="6" r="5"/>'
       '<path class="body" d="M8 22c0-7 7-11 15-11 6 0 10 2 12.5 5l3.5-.5c1.2 0 1.6 1 1.4 2l-.6 3.2c-.2.8-.9 1.3-1.7 '
       '1.3h-1.4c-.8 2.6-2.6 4.6-5 5.8l.3 3.2h-4.6l-.5-2.2c-1.5.2-3.2.2-4.8 0l-.5 2.2h-4.6l.3-3.6C11 27.2 8 25.2 8 22z"/>'
       '<path class="ear" d="M16 13.2l-1.2-4.4 5 2.4z"/><rect class="slot" x="19" y="13.6" width="8" height="2" rx="1"/>'
       '<circle class="eye" cx="31.5" cy="18.5" r="1.3"/><path class="tail" d="M8.2 21c-3 .4-4-2.6-1.6-3.4" fill="none"/></svg>')

PAGE_CSS = f"""
<style>
.iln-logo,.iln-logo:hover{{text-decoration:none!important}} .iln-logo span{{color:#1B1B1B!important}}
{FONT_CSS}
{BASE_CSS}
html,body,.stApp,:where(.stApp) :where(p,div,label,input,button,li,td,th,a){{font-family:'Inter',system-ui,sans-serif}}
[data-testid="stIconMaterial"],[data-testid="stExpanderIcon"] span,span[translate="no"]{{font-family:'Material Symbols Rounded'!important}}
.stApp{{background:{PAPER}}}
header[data-testid="stHeader"]{{display:none}}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{{display:none}}
.block-container{{padding-top:0!important;max-width:1260px!important;padding-left:2.2rem!important;padding-right:2.2rem!important}}
#MainMenu,footer{{visibility:hidden}}
iframe{{border:none}}
/* piggy-bank navigation */
.iln-nav{{position:sticky;top:0;z-index:999;background:rgba(250,247,242,.96);backdrop-filter:blur(6px);border-bottom:3px solid {INK};margin:0 -2.2rem 18px;padding:12px 2.2rem 8px}}
.iln-in{{display:flex;align-items:center;gap:28px}}
.iln-logo{{display:flex;align-items:center;gap:10px;font-weight:700;letter-spacing:2px;font-size:13px;white-space:nowrap;color:{INK};text-decoration:none!important}}
.iln-logo b{{background:{RED};color:#fff;padding:3px 7px;border-radius:3px;letter-spacing:1px}}
.track{{flex:1;position:relative;height:64px}}
.track:before{{content:"";position:absolute;left:0;right:0;top:30px;height:5px;background:{RED};border-radius:3px;z-index:0}}
.stops{{position:absolute;inset:0;display:flex;justify-content:space-between}}
.stop{{position:relative;z-index:1;display:flex;flex-direction:column;align-items:center;gap:2px;text-decoration:none!important;color:{MUTED}!important}}
.stop span{{font-size:10px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;white-space:nowrap}}
.pig{{width:46px;height:38px;overflow:visible;transition:transform .25s}}
.pig .body,.pig .ear{{fill:#F6D7C8;stroke:{INK};stroke-width:1.8;stroke-linejoin:round}}
.pig .slot,.pig .eye{{fill:{INK}}} .pig .tail{{stroke:{INK};stroke-width:1.8;stroke-linecap:round}}
.pig .coin{{fill:{YELLOW};stroke:{INK};stroke-width:1.5;opacity:0;transform:translateY(-10px)}}
.stop:hover .pig{{animation:wiggle .5s ease}}
@keyframes wiggle{{0%,100%{{transform:rotate(0)}}25%{{transform:rotate(-9deg)}}75%{{transform:rotate(9deg)}}}}
.stop.on .pig .body,.stop.on .pig .ear{{fill:{RED}}} .stop.on .pig .slot,.stop.on .pig .eye{{fill:#fff}} .stop.on span{{color:{RED2}}}
.stop.on .pig .coin{{animation:drop 1.6s ease-in infinite}}
@keyframes drop{{0%{{opacity:0;transform:translateY(-14px)}}25%{{opacity:1;transform:translateY(-8px)}}70%{{opacity:1;transform:translateY(4px)}}100%{{opacity:0;transform:translateY(8px)}}}}
@media (max-width:1100px){{.stop span{{display:none}} .iln-logo span{{display:none}}}}
/* streamlit widgets in the paper style */
.stButton>button,.stDownloadButton>button{{border:2.5px solid {INK}!important;border-radius:999px!important;font-weight:700!important;letter-spacing:1px;text-transform:uppercase;font-size:13px!important;background:transparent!important;color:{INK}!important}}
.stButton>button:hover,.stDownloadButton>button:hover{{background:{INK}!important;color:{PAPER}!important}}
[data-testid="stFileUploaderDropzone"]{{background:#fff!important;border:2px dashed {INK}!important;border-radius:14px!important}}
.stTextInput input{{background:#fff!important;border:2px solid {INK}!important;border-radius:10px!important;font-size:17px!important}}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{{border:2px solid {INK};border-radius:10px}}
div[data-testid="stPills"] button{{border:2px solid {INK}!important;border-radius:999px!important;background:{YELLOW}!important;color:{INK}!important;font-weight:700!important}}
.stAlert{{border-radius:12px}}
</style>
"""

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
