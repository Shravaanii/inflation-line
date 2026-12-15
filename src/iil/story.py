"""Illustrated, interactive panels. Each panel is a small HTML page (SVG + a little JavaScript)
drawn inside the Streamlit app; Python passes it the numbers as JSON."""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from .theme import BASE_CSS, FONT_CSS

JS_DIR = Path(__file__).parent / "story_js"

PANEL_CSS = """
html,body{margin:0;padding:0;background:#FAF7F2;color:#1B1B1B;font-family:'Inter',system-ui,sans-serif;overflow-x:hidden}
.stage{position:relative}
.two{display:grid;grid-template-columns:1fr 1.15fr;gap:36px;align-items:center}
input[type=range]{width:100%;accent-color:#BC002D;height:26px}
.ticks{display:flex;justify-content:space-between;font-size:11px;color:#5E5850;letter-spacing:1px;margin-top:2px}
.boards{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(96px,1fr);gap:7px;margin-top:10px;overflow-x:auto;padding:6px 0 4px}
.bd{background:#1B1B1B;color:#F2C230;border-radius:4px;padding:9px;min-height:96px;transition:transform .2s,background .2s;cursor:pointer;
  -webkit-mask:radial-gradient(circle 6px at 0 50%,transparent 5px,#000 6px) left/51% 100% no-repeat,radial-gradient(circle 6px at 100% 50%,transparent 5px,#000 6px) right/51% 100% no-repeat}
.bd:hover,.bd.on{transform:translateY(-5px);background:#BC002D} .bd.on{color:#fff}
.bd .y{font-size:10.5px;color:#aaa;letter-spacing:1px} .bd .n{font-weight:700;font-size:11.5px;text-transform:uppercase;margin:4px 0;overflow-wrap:anywhere;hyphens:auto}
.bd .d{font-size:11.5px;color:#eee;line-height:1.3}
.paper{margin-top:22px;background:#fff;border:2.5px solid #1B1B1B;border-radius:4px;padding:22px 28px 20px;box-shadow:8px 8px 0 #E5DED2}
.mast{display:flex;justify-content:space-between;border-top:4px double #1B1B1B;border-bottom:1px solid #1B1B1B;padding:6px 0;
  font-size:11px;font-weight:700;letter-spacing:2px;color:#5E5850}
.mast span:first-child{color:#1B1B1B;font-family:'Noto Serif Display',serif;font-size:14px;letter-spacing:3px}
.pname{margin-top:14px;display:inline-block;background:#BC002D;color:#fff;font-size:11px;font-weight:700;letter-spacing:2px;padding:4px 8px;text-transform:uppercase}
.ph{font-family:'Noto Serif Display',serif;font-weight:900;font-size:34px;line-height:1.1;margin:8px 0 14px}
.pgrid{display:grid;grid-template-columns:1.25fr 1fr;gap:30px}
.pcol h4,.yh h4{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#A8001F;margin:12px 0 4px}
.pcol p{font-size:15px;line-height:1.6;margin:0}
.nums{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.nums div{border:2px solid #1B1B1B;border-radius:6px;padding:10px}
.nums b{display:block;font-family:'Noto Serif Display',serif;font-weight:900;font-size:26px}
.nums span{font-size:12px;color:#5E5850}
.arrow3{display:flex;gap:6px;margin:14px 0;align-items:stretch}
.arrow3 div{flex:1;background:#F1EBE0;padding:8px 10px;clip-path:polygon(0 0,88% 0,100% 50%,88% 100%,0 100%,10% 50%)}
.arrow3 div:first-child{clip-path:polygon(0 0,88% 0,100% 50%,88% 100%,0 100%)}
.arrow3 .now{background:#1B1B1B;color:#F2C230}
.arrow3 span{display:block;font-size:10.5px;letter-spacing:1px;text-transform:uppercase;padding-left:10px}
.arrow3 b{display:block;font-size:20px;padding-left:10px}
.gl{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.gl>div{border-radius:6px;padding:10px 12px} .gl .g{background:#E6F2E9} .gl .l{background:#FBE3E6}
.gl h5{margin:0 0 4px;font-size:11px;letter-spacing:2px;text-transform:uppercase} .gl p{margin:0;font-size:13.5px;line-height:1.5}
.yh{border-top:1px solid #E5DED2;margin-top:14px} .yh ul{margin:4px 0 0;padding-left:18px;columns:2;column-gap:30px}
.yh li{font-size:14px;line-height:1.55;margin-bottom:4px;break-inside:avoid}
.pnav{display:flex;justify-content:space-between;margin-top:12px}
.pnav button{font:700 13px Inter;border:2px solid #1B1B1B;background:#fff;border-radius:20px;padding:7px 16px;cursor:pointer}
.pnav button:hover{background:#F2C230} .pnav button:disabled{opacity:.3;cursor:default}
.tagsgrid{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:14px}
.cbar{display:flex;gap:3px;height:58px;margin-top:8px}
.cbar div{border:2px solid #1B1B1B;border-radius:6px;padding:6px 8px;overflow:hidden;white-space:nowrap;min-width:0}
.cbar b{display:block;font-family:'Noto Serif Display',serif;font-size:18px}.cbar span{font-size:11px}
.tag{border:2px solid #1B1B1B;border-radius:8px;padding:8px 10px;font-size:12.5px;line-height:1.3;position:relative}
.tag b{display:block;font-family:'Noto Serif Display',serif;font-size:20px;font-weight:900}
.ptags{display:flex;gap:14px;flex-wrap:wrap;margin:6px 0 16px;padding-top:16px;border-top:3px solid #1B1B1B}
.ptag{position:relative;width:150px;background:#fff;border:2.5px solid #1B1B1B;border-radius:8px 8px 8px 8px;padding:12px 12px 10px 24px;cursor:pointer;transition:transform .2s;
  clip-path:polygon(14px 0,100% 0,100% 100%,14px 100%,0 50%)}
.ptag:hover{transform:translateY(-4px) rotate(-1.5deg)}
.ptag i{position:absolute;left:8px;top:50%;width:7px;height:7px;margin-top:-4px;border-radius:50%;background:#1B1B1B}
.ptag .m{font-size:10.5px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#5E5850}
.ptag .n{font-weight:700;font-size:13px;margin:3px 0 4px} .ptag .v{font-family:'Noto Serif Display',serif;font-weight:900;font-size:26px}
.ptag.up .v{color:#BC002D} .ptag.down .v{color:#2B6CB0} .ptag .u{font-size:11.5px;color:#5E5850}
.fcards{display:grid;grid-template-columns:repeat(12,1fr);gap:6px;margin-top:8px}
.fc{border:2px solid #1B1B1B;border-radius:8px;padding:8px 6px;text-align:center;background:#fff;cursor:pointer;transition:transform .2s}
.fc:hover{transform:translateY(-4px);background:#F2C230}
.fc .m{font-size:10.5px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#5E5850;line-height:1.25}
.fc .v{font-family:'Noto Serif Display',serif;font-weight:900;font-size:21px;margin-top:4px} .fc .d{font-size:10.5px;font-weight:700}
.fc .up{color:#BC002D} .fc .dn{color:#2F7D4F}
.home{display:grid;grid-template-columns:1.05fr 1fr;gap:40px;align-items:center}
.inside{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:26px 0 28px}
.inside div{border-top:3px solid #1B1B1B;padding-top:12px}
.inside b{display:block;font-family:'Noto Serif Display',serif;font-size:21px;margin-bottom:6px}
.inside span{font-size:14.5px;line-height:1.5;color:#5E5850}
.caption{font-size:13px;color:#5E5850;text-align:center;font-style:italic;margin-top:6px}
.chapters{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:8px}
.chap{display:block;border:2.5px solid #1B1B1B;border-radius:12px;padding:14px;text-decoration:none;color:#1B1B1B;background:#fff;transition:transform .2s,box-shadow .2s}
.chap:hover{transform:translateY(-4px);box-shadow:5px 5px 0 #1B1B1B}
.chap .i{font-size:11px;font-weight:700;letter-spacing:2px;color:#A8001F} .chap .t{font-family:'Noto Serif Display',serif;font-weight:900;font-size:21px;margin:6px 0 4px}
.chap .d{font-size:13px;line-height:1.45;color:#5E5850}
@media (max-width:900px){.two,.home,.pgrid{grid-template-columns:1fr}.tagsgrid{grid-template-columns:repeat(2,1fr)}.chapters,.inside{grid-template-columns:1fr 1fr}.fcards{grid-template-columns:repeat(6,1fr)}}
"""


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
    body = f"""
<div class="kick" style="margin-top:28px"><span>India · a data story</span><span>2014 → 2026</span></div>
<div class="home"><div>
<div class="h1">Prices don't just rise. <span style="color:#BC002D">They run.</span></div>
<p class="body">Every month, the Government of India checks the price of hundreds of everyday things, from tomatoes to
school fees. This project follows those prices from 2014 to November 2026, like a line drawn through India's recent history, and
asks three simple questions.</p>
<div class="inside">
<div><b>What happened?</b><span>Ride the line through demonetisation, GST, the lockdown and the tomato summer.</span></div>
<div><b>Why?</b><span>See which part of your shopping basket pushed prices, and which shocks were truly unusual.</span></div>
<div><b>What next?</b><span>Compare it with gold and the world, find your own inflation, and see where prices may head.</span></div>
</div>
<a class="btn solid" href="/ride" target="_top">Board the line →</a>
</div><div>{art}
<div class="caption">Central banks spend their lives trying to hold it back. Sometimes it pulls them off their feet.</div></div></div>
<div class="label" style="margin:44px 0 6px">The chapters</div>
<div class="chapters">{ch}</div>
<div class="foot"><span>Data: Ministry of Statistics and Programme Implementation (MoSPI) · World Bank · Federal Reserve</span><span>Index 00 · Home</span></div>
"""
    panel(body, {}, ["home.js"], height=1120)


def ride(data: dict):
    body = """<div class="stage" id="routeStage"><svg id="route" viewBox="0 0 1160 340" width="100%"></svg><div class="pop" id="routePop"></div></div>
<div class="hint">Run your cursor along the line · click any ticket to read what happened</div><div class="boards" id="boards"></div>
<div class="paper" id="paper"></div>"""
    panel(body, data, ["ride.js"], height=1240)


def needle(data: dict):
    body = """<div class="two"><div>
<div class="big" id="nv">–</div><div class="label" id="nm" style="margin:6px 0 16px">–</div>
<input type="range" id="ns" min="0" max="0" value="0"><div class="ticks" id="nticks"></div>
<div class="say" id="nsay" style="margin-top:16px"></div></div>
<div><div class="stage" id="gStage"><svg id="gauge" viewBox="0 0 600 440" width="100%"></svg><div class="pop" id="gPop"></div></div>
<div class="hint">Grab the yellow knob and pull the needle anywhere</div></div></div>"""
    panel(body, data, ["needle.js"], height=560)


def policy(data: dict):
    body = """<div class="stage" id="pStage"><svg id="psvg" viewBox="0 0 1160 360" width="100%"></svg><div class="pop" id="pPop"></div></div>
<div class="hint">Hover anywhere for the real interest rate · hover a dot for each RBI decision</div>"""
    panel(body, data, ["policy.js"], height=430)


def reins(data: dict):
    body = """<div class="two"><div>
<div class="big" id="rv">–</div><div class="label" id="ry" style="margin:6px 0 16px">–</div>
<input type="range" id="rs" min="0" max="0" value="0"><div class="ticks" id="rticks"></div>
<div class="say" id="rsay" style="margin-top:16px"></div></div>
<div><div class="stage" id="hStage"><svg id="horse" viewBox="0 0 600 430" width="100%"></svg><div class="pop" id="hPop"></div></div>
<div class="hint">Grab the red arrow head and pull it up or down</div></div></div>"""
    panel(body, data, ["reins.js"], height=560)


def market(data: dict):
    body = """<div class="stage" id="mStage"><svg id="msvg" viewBox="0 0 1160 380" width="100%"></svg><div class="pop" id="mPop"></div></div>
<div class="hint">Hover a year · * the year is not over yet</div>"""
    panel(body, data, ["market.js"], height=450)


def basket(data: dict):
    body = """<div style="display:flex;align-items:flex-end;justify-content:space-between;gap:30px;margin-bottom:12px">
<div><div class="label">Month</div><div class="serif" style="font-weight:900;font-size:30px" id="bm">–</div></div>
<div style="flex:1;max-width:520px"><input type="range" id="bs" min="0" max="0" value="0"><div class="ticks"><span>Jan 2026</span><span>Apr</span><span>Jul</span><span>Latest</span></div></div>
<div style="text-align:right"><div class="label">Headline inflation</div><div class="serif" style="font-weight:900;font-size:30px;color:#BC002D" id="bh">–</div></div></div>
<div class="stage" id="bStage"><svg id="bsvg" viewBox="0 0 1160 440" width="100%"></svg><div class="pop" id="bPop"></div></div>
<div class="hint">Hover over a block · drag the month</div>
<div class="label" style="margin-top:20px">Where the headline number comes from: points each part adds</div>
<div class="cbar" id="cbar"></div>
<div class="label" style="margin-top:22px">This month's extremes: the five items rising fastest and the five falling most</div><div class="tagsgrid" id="tags"></div>"""
    panel(body, data, ["basket.js"], height=1020)


def shocks(data: dict):
    body = """<div class="label">The biggest shocks in the last three years of the detailed data (2021–2024)</div><div class="ptags" id="stags"></div>
<div class="stage" id="sStage"><svg id="ssvg" viewBox="0 0 1160 600" width="100%"></svg><div class="pop" id="sPop"></div></div>
<div class="hint">Hover over a tag or a dot · red = unusual jump · blue = unusual drop · bigger = more unusual</div>"""
    panel(body, data, ["shocks.js"], height=data.get("height", 820))


def gold(data: dict):
    body = """<div style="display:flex;align-items:flex-end;gap:30px;margin-bottom:4px">
<div><div class="label">Starting year</div><div class="serif" style="font-weight:900;font-size:40px" id="gy">–</div></div>
<div style="flex:1;max-width:560px"><input type="range" id="gs" min="0" max="0" value="0"><div class="ticks"><span>2013</span><span>2016</span><span>2019</span><span>2023</span></div></div></div>
<svg id="gsvg" viewBox="0 0 1160 350" width="100%"></svg>
<div class="say" id="gsay" style="max-width:none;margin:6px 0 30px"></div>
<div class="label">Gold vs everyday prices · both start at 100 in January 2014</div>
<div class="stage" id="lStage"><svg id="lsvg" viewBox="0 0 1160 340" width="100%"></svg><div class="pop" id="lPop"></div></div>
<div class="hint">Run your cursor along the lines</div>"""
    panel(body, data, ["gold.js"], height=1040)


def forecast(data: dict):
    body = """<div class="stage" id="fStage"><svg id="fsvg" viewBox="0 0 1160 380" width="100%"></svg><div class="pop" id="fPop"></div></div>
<div class="hint">Run your cursor along the line · or hover a month below</div><div class="fcards" id="fcards"></div>"""
    panel(body, data, ["forecast.js"], height=600)
