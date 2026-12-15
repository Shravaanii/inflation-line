"""The app's pages: one chapter each, in the order of the piggy-bank line."""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

import json
from datetime import datetime, timezone
from pathlib import Path

from . import llm, personal, story, tools
from .appdata import (basket_data, facts, forecast_data, gold_data, has_table, item_extremes, meta, monthly,
                      needle_data, needle_stats, q, reins_data, series_data, shocks_data)
from .theme import foot, header

CHAPTERS = [  # (key, index label, title, description, url)
    ("ride", "INDEX 01", "The ride", "Twelve years of prices as one red line, and the story behind every turn.", "ride"),
    ("basket", "INDEX 02", "The basket", "The new 2026 basket: what we buy, and which part is pushing prices now.", "basket"),
    ("shocks", "INDEX 03", "The shocks", "Onion +118%, silver +160%: the prices that snapped, then and now.", "shocks"),
    ("needle", "INDEX 04", "The needle", "The RBI's 4% target, its rate decisions, and the real interest rate.", "needle"),
    ("reins", "INDEX 05", "The reins", "Calm years, wild years, and how the stock market did in each.", "reins"),
    ("gold", "INDEX 06", "Gold", "₹10,000 in a piggy bank or in gold: which kept its value?", "gold"),
    ("world", "INDEX 07", "The world", "How India's inflation compares with other major economies.", "world"),
    ("next", "INDEX 08", "Next stop", "Where prices may head over the next twelve months, and how sure we are.", "next-stop"),
    ("yours", "INDEX 09", "Your inflation", "Upload your own spending and get your personal inflation rate.", "your-inflation"),
    ("tools", "INDEX 10", "Toolkit", "Did your pay rise beat inflation? Type in your salary and find out.", "toolkit"),
    ("ask", "INDEX 11", "Ask", "Ask a question in plain English and get a receipt with the answer.", "ask"),
    ("news", "INDEX 12", "Newsroom", "The latest inflation headlines from Indian news, refreshed every two days.", "newsroom"),
]


def _chapters(hide):
    return [(i, t, d, u) for k, i, t, d, u in CHAPTERS if k not in hide]


def home(hide=frozenset()):
    story.home(_chapters(hide))


def ride():
    header(1, "The ride", "Twelve years, eleven turning points, one red line.",
           "The line climbs when prices rise faster. Run your cursor along it to see any month, or click a ticket "
           "to read the full story of that moment: what happened, why prices moved, who gained, who lost.")
    story.ride(series_data())
    foot("Official headline CPI inflation, MoSPI: base 2012 up to Dec 2025, the new base-2024 series from Jan 2026",
         "Index 01 · The ride")


def basket():
    header(2, "The basket", "Food is still the biggest block, but no longer half.",
           "In February 2026 India started measuring prices with a new basket, closer to what families buy today. "
           "Each block is one part of it, sized by its weight and coloured by how fast its prices are rising. "
           "Drag through 2026 and watch food turn red.")
    story.basket(basket_data())
    foot("MoSPI CPI (base 2024=100), 12 COICOP divisions, combined. Points added = weight × the division's price "
         "change ÷ last year's overall index.", "Index 02 · The basket")


def _extremes_html() -> str:
    t = item_extremes()
    hi = t[(t.side == "high") & (t["rank"] == 1)]
    lo = t[(t.side == "low") & (t["rank"] == 1)]
    cards = []
    for d, n, v in hi[["date", "item", "yoy"]].itertuples(index=False):
        low = lo[lo.date == d]
        n2, v2 = (low.item.iloc[0], f"{low.yoy.iloc[0]:+.0f}%") if len(low) else ("not listed", "")
        cards.append(f"""<div class="xcard"><div class="xm">{d:%b %Y}</div>
<div class="xu"><span>▲</span><b>{v:+.0f}%</b><i>{html.escape(n)}</i></div>
<div class="xd"><span>▼</span><b>{v2}</b><i>{html.escape(str(n2))}</i></div></div>""")
    onion = t[(t["item"] == "Onion")]
    trail = " → ".join(f"{d:%b} {v:+.0f}%" for d, v in zip(onion.date, onion.yoy))
    return f"""<style>
.xgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:10px}}
.xcard{{background:#1B1B1B;color:#fff;border-radius:6px;padding:10px 12px;font-family:'Courier New',monospace}}
.xm{{font-size:11px;letter-spacing:2px;color:#F2C230;text-transform:uppercase;margin-bottom:6px}}
.xu,.xd{{display:flex;align-items:baseline;gap:6px;margin:2px 0}} .xu span{{color:#FF6B6B}} .xd span{{color:#6FB3FF}}
.xu b,.xd b{{font-size:18px}} .xu b{{color:#FF6B6B}} .xd b{{color:#6FB3FF}} .xcard i{{font-style:normal;font-size:12px;color:#ddd}}
</style>
<div class="label" style="margin-top:30px">2026, item by item: the biggest riser and the biggest faller each month</div>
<div class="xgrid">{''.join(cards)}</div>
<div class="say" style="max-width:none;margin-top:14px">The onion trail of 2026: {trail}. In January onions were
<b>cheaper</b> than a year before. By November they cost more than double. Silver jewellery led the list for most of
the first half of the year, as world silver prices soared.</div>"""


def shocks():
    header(3, "The shocks", "Some months, prices simply snap.",
           "Two ways to see it. Below, every month from 2013 to 2024 when a category moved far more than is normal "
           "for that time of year. Then 2026, item by item, from the new series: the biggest riser and faller each month.")
    story.shocks(shocks_data())
    st.markdown(_extremes_html(), unsafe_allow_html=True)
    foot("2013–2024: month-on-month change vs the usual move for that month, robust z-score above 3.5 (old series, "
         "20 subgroups). 2026: items with the highest and lowest yearly inflation in each MoSPI release.",
         "Index 03 · The shocks")


def _cards(items) -> str:
    return "<div class='ncards'>" + "".join(
        f"<div><b>{html.escape(str(v))}</b><span>{html.escape(k)}</span></div>" for v, k in items) + "</div>"


CARD_CSS = """<style>.ncards{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:22px 0 10px}
.ncards div{border:2.5px solid #1B1B1B;border-radius:8px;padding:12px 14px;background:#fff}
.ncards b{display:block;font-family:'Noto Serif Display',serif;font-weight:900;font-size:30px}
.ncards span{font-size:12.5px;color:#5E5850;line-height:1.35;display:block}</style>"""


def needle():
    header(4, "The needle", "Someone is always pulling it back to 4.",
           "The Reserve Bank of India aims to keep inflation near 4%, and anywhere between 2% and 6% is acceptable. "
           "Drag through the months and watch how hard it has to pull.")
    story.needle(needle_data())
    s = needle_stats()
    st.markdown(CARD_CSS + _cards([
        (f"{s['months_in_band']}/{s['months']}", "months inside the 2–6% band since the MPC began (Oct 2016)"),
        (str(s["months_above"]), "months above the 6% limit in that time"),
        (str(s["months_below"]), "months below the 2% floor (most in late 2025)"),
        (f"{s['repo']:.2f}%", f"repo rate now, after two hikes in 2026"),
        (f"{s['real']:+.2f}", "real interest rate now: repo minus inflation"),
    ]), unsafe_allow_html=True)
    st.markdown(f"""<div class="kick" style="margin-top:34px">The rope</div>
<div class="h2" style="margin:4px 0 6px">How the RBI pulls: the repo rate</div>
<div class="body" style="max-width:860px">The repo rate is what banks pay to borrow from the RBI. When inflation runs hot,
the RBI raises it, loans get dearer, people and firms borrow and spend less, and prices cool. The gap between the two
lines is the <b>real interest rate</b>. Green means money is tight (good for savers); red means prices are rising faster
than the rate (good for borrowers).</div>""", unsafe_allow_html=True)
    story.policy(needle_data())
    foot("Needle = headline CPI inflation, % year on year. Repo rate: RBI monetary policy statements, every change since "
         "2014.", "Index 04 · The needle")


def reins():
    header(5, "The reins", "Some years it trots. Some years it bucks.",
           "Each year's average inflation sets how high the arrow rears. Above 6%, it starts pulling people off "
           "their feet. 2026 is the average of the eleven months so far.")
    d = reins_data()
    story.reins(d)
    n = q("SELECT * FROM nifty_yearly ORDER BY year")
    h = monthly()
    first, last = n.iloc[0], n.iloc[-1]
    start_close = float(first.close / (1 + first.return_pct / 100))
    nifty_x = float(last.close) / start_close
    li = h.set_index("date").linked_index
    price_x = float(li.iloc[-1] / li[li.index >= "2014-01-01"].iloc[0])
    beat = sum(1 for r in d["NIFTY"] if r[4] is not None and r[4] > 0 and not r[3])
    full = sum(1 for r in d["NIFTY"] if not r[3])
    st.markdown(f"""<div class="kick" style="margin-top:34px">The trading floor</div>
<div class="h2" style="margin:4px 0 6px">Did the stock market outrun inflation?</div>
<div class="body" style="max-width:880px">Each bar is the Nifty 50's return in that year; the yellow dots are that year's
average inflation. When the bar is taller than the dot, shares beat rising prices. Shares are bumpy: they can fall in a
year when prices rise, as in 2026, when foreign investors pulled money out and oil prices jumped.</div>""",
                unsafe_allow_html=True)
    story.market(d)
    st.markdown(CARD_CSS + _cards([
        (f"{beat}/{full}", "full years when the Nifty beat that year's inflation"),
        (f"₹{10000 * nifty_x:,.0f}", "₹10,000 in the Nifty at the end of 2013, today (price only, no dividends)"),
        (f"₹{10000 * price_x:,.0f}", "what you'd need today to buy what ₹10,000 bought in Jan 2014"),
        (f"{last.return_pct:+.1f}%", "Nifty in 2026 so far, after falling about 13% by September"),
        (f"{q('SELECT round(avg(return_pct),1) FROM nifty_yearly WHERE NOT partial').iloc[0,0]}%",
         "average yearly Nifty return, 2014–2025"),
    ]), unsafe_allow_html=True)
    foot("Yearly average of official headline CPI. Nifty 50 year-end closes (NSE), price index without dividends; 2026 "
         "uses the 11 Dec 2026 close. Past returns say nothing certain about future ones; this is not investment advice.",
         "Index 05 · The reins")


def gold():
    header(6, "Gold", "₹10,000 in a piggy bank, or ₹10,000 in gold?",
           "Pick a starting year. Cash in a piggy bank keeps its number but loses buying power as prices rise. "
           "Gold's value moves with the market.")
    d = gold_data()
    if d is None:
        st.info("Gold data is not loaded. Run `python run_pipeline.py` with the files in data/gold/.")
        return
    story.gold(d)
    gm = meta().get("gold") or {}
    if gm:
        st.markdown(
            f"<div class='say' style='max-width:none;margin-top:6px'>Best calendar year for gold: "
            f"<b>{gm['gold_best_year']} ({gm['gold_best_year_pct']:+.1f}%)</b> · worst: <b>{gm['gold_worst_year']} "
            f"({gm['gold_worst_year_pct']:+.1f}%)</b> · latest: <b>₹{gm['gold_latest_inr_10g']:,} per 10 g</b> "
            f"({gm['gold_latest_month']}).</div>", unsafe_allow_html=True)
    foot("Gold: World Bank international price converted to rupees per 10 g at the Federal Reserve's rupee rate. "
         "Jewellers' prices in India are higher (import duty, GST, making charges). This is data, not investment "
         "advice.", "Index 06 · Gold")


def world():
    header(7, "The world", "India against the world's major economies.")
    if not has_table("global_latest"):
        st.markdown("<div class='say' style='max-width:none'>This chapter is waiting for its data. Download the OECD "
                    "CPI file from FRED (see the README), put it in <code>data/global/</code> and run the "
                    "pipeline again.</div>", unsafe_allow_html=True)
        return
    import plotly.graph_objects as go
    g = q("SELECT * FROM global_latest ORDER BY gap_to_target")
    fig = go.Figure(go.Bar(y=g.country, x=g.gap_to_target, orientation="h",
                           marker_color=["#F2C230" if c == "India" else ("#BC002D" if v > 0 else "#2B6CB0")
                                         for c, v in zip(g.country, g.gap_to_target)],
                           marker_line_color="#1B1B1B", marker_line_width=2,
                           customdata=g[["yoy", "target"]].round(2).values,
                           hovertemplate="%{y}: %{customdata[0]}% vs target %{customdata[1]}%<extra></extra>"))
    fig.update_layout(height=460, paper_bgcolor="#FAF7F2", plot_bgcolor="#FAF7F2", margin=dict(l=10, r=10, t=10, b=10),
                      xaxis_title="points above (+) or below (−) each central bank's target", font=dict(family="Inter"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    foot("OECD CPI via FRED; India from MoSPI", "Index 07 · The world")


def next_stop():
    header(8, "Next stop", "Where prices may head next.",
           "Four forecasting models were tested on the past: at each of 24 months, each model only saw data up to "
           "that month and had to predict the next twelve. The one with the smallest errors draws the dashed line.")
    story.forecast(forecast_data())
    sc = q("SELECT * FROM forecast_scores ORDER BY mae_all")
    stab = q("SELECT mae_all FROM stability")
    best, naive = sc.iloc[0], sc[sc.model.str.startswith("Naive")].mae_all.iloc[0]
    rows = "".join(f"<tr><td>{html.escape(r.model)}</td><td>{r.mae_all:.2f}</td><td>{r.mae_h1:.2f}</td>"
                   f"<td>{r.mae_h12:.2f}</td></tr>" for r in sc.itertuples())
    st.markdown(f"""
<div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:22px">
<div class="say" style="max-width:none;font-weight:400"><div class="label">How much to trust it</div>
<p style="margin:8px 0 0;line-height:1.6">The best model, <b>{html.escape(best.model)}</b>, was off by
<b>{best.mae_all:.2f} points</b> on average, <b>{100 * (1 - best.mae_all / naive):.0f}% better</b> than simply assuming
inflation stays the same. The gradient boosting model was tuned with Optuna five separate times; its error stayed between
<b>{stab.mae_all.min():.2f}</b> and <b>{stab.mae_all.max():.2f}</b>, so the comparison is not luck.</p>
<p style="margin:10px 0 0;line-height:1.6">The shaded range is wide because the test period was unusual: inflation fell
to a record low in 2025 and then climbed above 6% in 2026, so the models' past errors were large.</p>
<p style="margin:10px 0 0;line-height:1.6;color:#5E5850">It only knows past prices. A failed monsoon, an oil shock or a
policy change would surprise it.</p></div>
<div class="say" style="max-width:none;font-weight:400"><div class="label">Average error, in percentage points</div>
<table style="width:100%;border-collapse:collapse;margin-top:8px;font-size:14px">
<tr style="text-align:left;border-bottom:2px solid #1B1B1B"><th>Model</th><th>All</th><th>1 month</th><th>12 months</th></tr>
{rows}</table></div></div>""", unsafe_allow_html=True)
    foot("Rolling-origin backtest over the last 24 months of data; 80% range from each model's own past errors",
         "Index 08 · Next stop")


# ------------------------------------------------------------------ your inflation
@st.cache_data(show_spinner=False)
def _sorter_quality():
    return personal.model_quality()


def your_inflation():
    header(9, "Your inflation", "The official number is an average. What's yours?",
           "Upload your bank or UPI statement as a CSV. Each payment is sorted into a spending category, and your "
           "personal inflation rate is worked out from what you actually spend on, using the latest official prices.")
    cats = "".join(f"<div class='chip'><b>{html.escape(c)}</b><span>{html.escape(personal.CATEGORY_HELP[c])}</span></div>"
                   for c in personal.CATEGORIES)
    st.markdown(f"""<style>
.step{{display:flex;gap:12px;align-items:center;margin:26px 0 10px}} .step i{{font-style:normal;background:#1B1B1B;color:#F2C230;
 font-weight:700;border-radius:50%;width:30px;height:30px;display:grid;place-items:center}} .step b{{font-size:17px}}
.chips{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}}
.chip{{border:2px solid #1B1B1B;border-radius:8px;padding:8px 10px;background:#fff}} .chip b{{display:block;font-size:13px}}
.chip span{{font-size:11.5px;color:#5E5850;line-height:1.3}}
.colspec{{width:100%;border-collapse:collapse;font-size:13.5px;background:#fff}} .colspec td,.colspec th{{border:1.5px solid #1B1B1B;padding:6px 10px;text-align:left}}
.colspec th{{background:#F2C230}}
</style>
<div class="step"><i>1</i><b>What your file should look like</b></div>
<table class="colspec"><tr><th>Date</th><th>Narration / Description</th><th>Withdrawal Amt / Debit / Amount</th></tr>
<tr><td>05/11/2026</td><td>UPI/DR/412398765432/SWIGGY/YESB/swiggy@ybl</td><td>349.00</td></tr>
<tr><td>07/11/2026</td><td>POS 4521XXXX DMART THANE</td><td>1,840.50</td></tr>
<tr><td>10/11/2026</td><td>ACH D- HDFC BANK HOME LOAN EMI</td><td>21,500.00</td></tr></table>
<p style="font-size:13px;color:#5E5850;margin-top:8px">Most Indian bank statements downloaded as CSV already look like this.
Column names can differ: you will be able to pick the right columns after uploading. Lines above the table, like the
account holder's name, are skipped. Money coming in (salary, refunds) is ignored.</p>
<div class="step"><i>2</i><b>The categories it sorts into</b></div><div class="chips">{cats}</div>
<div class="step"><i>3</i><b>Upload, or try a sample statement</b></div>""", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1.3, 1, 1])
    up = c1.file_uploader("Your CSV", type=["csv", "txt"], label_visibility="collapsed")
    if c2.button("Try the sample statement", width="stretch"):
        st.session_state["tx_raw"], st.session_state["tx_name"] = personal.sample_csv().encode(), "sample"
        st.session_state.pop("tx_cat", None)
    c3.download_button("Download the sample", personal.sample_csv(), "sample_statement.csv", "text/csv", width="stretch")
    st.caption("Your file is only used in this session and is never saved or sent anywhere.")
    if up is not None and st.session_state.get("tx_name") != up.name:
        st.session_state["tx_raw"], st.session_state["tx_name"] = up.getvalue(), up.name
        st.session_state.pop("tx_cat", None)
    if "tx_raw" not in st.session_state:
        return
    try:
        table = personal.load_table(st.session_state["tx_raw"])
    except Exception as e:
        st.error(f"Couldn't read that file as a table: {e}")
        return
    guess = personal.guess_columns(table)
    st.markdown("<div class='step'><i>4</i><b>Check the columns</b></div>", unsafe_allow_html=True)
    opts = ["(none)"] + list(table.columns)
    pick = lambda col, label, key, k: col.selectbox(label, opts, index=opts.index(guess[k]) if guess[k] in opts else 0, key=key)
    a, b, c, d = st.columns(4)
    cols = {"date": pick(a, "Date", "c_date", "date"), "description": pick(b, "Description", "c_desc", "description"),
            "amount": pick(c, "Amount (one column)", "c_amt", "amount"), "debit": pick(d, "Or: debit / withdrawal", "c_deb", "debit")}
    cols = {k: (None if v == "(none)" else v) for k, v in cols.items()}
    with st.expander(f"Preview: first rows of {html.escape(st.session_state['tx_name'])}"):
        st.dataframe(table.head(6), hide_index=True, width="stretch")
    key = tuple(sorted(cols.items(), key=lambda kv: kv[0]))
    if st.session_state.get("tx_cols") != key:
        st.session_state["tx_cols"] = key
        st.session_state.pop("tx_cat", None)
    if "tx_cat" not in st.session_state:
        try:
            tx = personal.read_transactions(st.session_state["tx_raw"], {**cols, "credit": None})
        except Exception as e:
            st.error(f"{e} Pick the right columns above.")
            return
        if tx.empty:
            st.error("No spending rows were found. Check that the amount column is right.")
            return
        st.session_state["tx_cat"] = personal.categorise(tx)
    tx = st.session_state["tx_cat"]

    divs = q("SELECT date, code, yoy FROM divisions_2026")
    h = monthly()
    official, food = float(h.headline_yoy.iloc[-1]), float(h.food_yoy.iloc[-1])
    latest = f"{h.date.iloc[-1]:%B %Y}"
    cat_infl = personal.category_inflation(divs, food)
    res = personal.personal_rate(tx, cat_infl, official)
    if not res["ok"]:
        st.warning("None of the payments could be matched to a price category. Fix some categories below.")
    else:
        gap = res["gap"]
        word = "higher" if gap > 0 else "lower"
        pushers = ", ".join(res["top_pushers"])
        keys = list(dict.fromkeys(list(res["india_groups"]) + list(res["my_groups"])))
        bars = "".join(
            f"<div style='display:flex;align-items:center;gap:10px;margin:6px 0'><div style='width:150px;font-size:13px'>{k}</div>"
            f"<div style='flex:1;background:#EFE8DC;border-radius:4px;height:18px;position:relative'>"
            f"<div style='position:absolute;left:0;top:0;bottom:0;width:{min(100, res['my_groups'].get(k, 0))}%;background:#BC002D;border-radius:4px'></div>"
            f"<div style='position:absolute;left:{min(100, res['india_groups'].get(k, 0))}%;top:-3px;bottom:-3px;width:3px;background:#1B1B1B'></div></div>"
            f"<div style='width:120px;font-size:12.5px;text-align:right'><b>{res['my_groups'].get(k, 0):.0f}%</b> vs {res['india_groups'].get(k, 0):.0f}%</div></div>"
            for k in keys)
        contrib = sorted(res["contrib"].items(), key=lambda kv: -kv[1])
        crow = "".join(f"<tr><td>{k}</td><td>{res['weights'][k]:.1f}%</td><td>{res['category_inflation'][k]:.1f}%</td>"
                       f"<td><b>{v:.2f}</b></td></tr>" for k, v in contrib)
        st.markdown(f"""<div class="step"><i>5</i><b>Your result</b></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:start">
<div><div class="label">Your inflation · prices as of {latest}</div>
<div class="big" style="color:#BC002D">{res['rate']:.2f}<small>%</small></div>
<div class="label" style="margin:6px 0 14px">India's official: {official:.2f}%</div>
<div class="say">Your inflation is <b>{abs(gap):.2f} points {word}</b> than India's average, because of what you spend on.
The categories pushing your prices up most: <b>{html.escape(pushers)}</b>.</div>
<p style="font-size:13px;color:#5E5850;margin-top:12px">Counted ₹{res['counted_amount']:,.0f} of spending. Left out
₹{res['excluded_amount']:,.0f} of EMIs, investments, transfers and unclear payments, which are not prices.</p></div>
<div><div class="label">Your basket (red) vs India's average basket (black mark)</div>{bars}
<table style="width:100%;border-collapse:collapse;margin-top:16px;font-size:13.5px">
<tr style="text-align:left;border-bottom:2px solid #1B1B1B"><th>Category</th><th>Your share</th><th>Its inflation</th><th>Adds (points)</th></tr>
{crow}</table></div></div>""", unsafe_allow_html=True)

    qm = _sorter_quality()
    known = (tx.sorted_by == "known merchant").mean()
    st.markdown(f"""<div class="step"><i>6</i><b>Check how your {len(tx)} payments were sorted</b></div>
<p style="font-size:14px;line-height:1.6;max-width:900px">{known:.0%} matched a known merchant or spending word. The rest
were sorted by a text-classification model. In testing on {qm['unseen_test_rows']} bank-style payments from shops it had
never seen, the sorter got <b>{qm['unseen_test_accuracy']:.0%}</b> right, and left {qm['unseen_test_share_uncategorised']:.0%}
as unclear rather than guess. Change any category below and your result updates.</p>""", unsafe_allow_html=True)
    opts2 = list(personal.CATEGORIES) + ["Uncategorised"]
    view = tx.assign(date=tx.date.dt.strftime("%d %b %Y"))[["date", "description", "amount", "category", "sorted_by", "confidence"]]
    edited = st.data_editor(
        view, hide_index=True, width="stretch", height=380,
        column_config={"category": st.column_config.SelectboxColumn("category", options=opts2, required=True),
                       "sorted_by": st.column_config.TextColumn("sorted by"),
                       "confidence": st.column_config.ProgressColumn("confidence", min_value=0, max_value=1)},
        disabled=["date", "description", "amount", "sorted_by", "confidence"], key="tx_editor")
    if not edited["category"].equals(tx["category"]):
        st.session_state["tx_cat"] = tx.assign(category=edited["category"].values,
                                               sorted_by=["you" if a != b else s for a, b, s in
                                                          zip(edited["category"], tx["category"], tx["sorted_by"])])
        st.rerun()
    foot("Category inflation: MoSPI CPI (base 2024), latest month: food uses food inflation (CFPI), other categories "
         "use their CPI division. Personal rate = your spending shares × each category's inflation. Not financial advice.",
         "Index 09 · Your inflation")


# ------------------------------------------------------------------ ask
COINS = ["What is inflation right now?", "Why did onion prices rise?", "What pushed inflation up in November 2026?",
         "When was inflation lowest?", "What did the RBI do in 2026?", "Did the Nifty beat inflation?",
         "What happened during demonetisation?", "Did gold beat inflation?", "What will inflation be next year?",
         "Compare 2020 and 2026"]
COIN_CSS = """<style>
.counter{position:relative;background:#1B1B1B;border-radius:14px 14px 0 0;padding:16px 24px 0;margin-top:6px;color:#fff;overflow:hidden}
.counter .sign{display:flex;justify-content:space-between;align-items:center}
.counter .sign b{font-family:'Noto Serif Display',serif;font-size:26px;letter-spacing:2px;color:#F2C230}
.token{font-family:'Courier New',monospace;background:#000;border:2px solid #444;border-radius:6px;padding:6px 14px;
 color:#FF3B3B;font-size:22px;letter-spacing:4px;text-shadow:0 0 8px #FF3B3B}
.token small{display:block;font-size:9px;letter-spacing:2px;color:#888;text-shadow:none}
.lamp{display:inline-flex;align-items:center;gap:8px;font-size:12px;letter-spacing:1px;color:#ccc}
.lamp i{width:12px;height:12px;border-radius:50%;display:inline-block}
.glass{margin-top:14px;height:30px;background:repeating-linear-gradient(90deg,#2a2a2a 0 2px,transparent 2px 90px);
 border-top:3px solid #F2C230}
.ledge{background:#8A6A3B;height:16px;border-radius:0 0 10px 10px;margin-bottom:22px;box-shadow:0 6px 0 #6b5230}
.st-key-coins [data-testid="stButtonGroup"] button{border-radius:999px!important;
 background:radial-gradient(circle at 35% 30%,#FFF3B0,#F2C230 45%,#C99A12 100%)!important;border:3px solid #8A6A3B!important;
 color:#3d2c00!important;font-weight:700!important;padding:12px 18px!important;box-shadow:0 3px 0 #8A6A3B,inset 0 0 0 4px rgba(255,255,255,.35)!important;
 transition:transform .15s!important}
.st-key-coins [data-testid="stButtonGroup"] button:hover{transform:translateY(-3px) rotate(-2deg)!important}
.st-key-coins [data-testid="stButtonGroup"] button[aria-checked="true"],.st-key-coins [data-testid="stButtonGroup"] button[aria-pressed="true"]{background:radial-gradient(circle at 35% 30%,#ffd6dc,#BC002D 50%,#7a001c)!important;color:#fff!important}
.slip{border:2px dashed #1B1B1B;border-radius:6px;padding:4px 16px 2px;background:#FFFDF6;margin-top:10px}
.slip .h{display:flex;justify-content:space-between;font-size:11px;letter-spacing:2px;color:#5E5850;padding-top:8px}
@keyframes print{from{clip-path:inset(0 0 100% 0);transform:translateY(-14px)}to{clip-path:inset(0 0 0 0);transform:none}}
.receipt{max-width:700px;margin:20px auto 0;background:#fff;padding:22px 28px 34px;font-family:'Courier New',monospace;position:relative;
 box-shadow:0 2px 0 #E5DED2,8px 10px 0 rgba(0,0,0,.07);border:1px solid #E5DED2;animation:print 1.1s ease-out;
 -webkit-mask:radial-gradient(circle 7px at 50% 100%,transparent 6px,#000 7px) 0 0/18px 100% repeat-x}
.receipt .c{text-align:center} .receipt hr{border:none;border-top:2px dashed #1B1B1B;margin:12px 0}
.receipt .lbl{font-size:11px;color:#5E5850;letter-spacing:2px} .receipt .ans{font-weight:700;font-size:15.5px;line-height:1.5;margin:4px 0 12px;font-family:Inter,sans-serif}
.rcpt td,.rcpt th{padding:3px 8px!important;border:none!important;text-align:left;font-size:12.5px} .rcpt tr:nth-child(even){background:#FAF7F2}
.stamp{position:absolute;right:22px;top:70px;transform:rotate(-14deg);border:3px solid;border-radius:6px;padding:4px 10px;
 font-weight:900;letter-spacing:2px;font-size:13px;opacity:.85;font-family:Inter,sans-serif}
.st-key-slip button[data-testid="stBaseButton-secondaryFormSubmit"]{background:#BC002D!important;color:#fff!important;
 border:2.5px solid #1B1B1B!important;border-radius:6px!important;font-weight:700!important;letter-spacing:1px;box-shadow:4px 4px 0 #1B1B1B!important}
.st-key-slip button[data-testid="stBaseButton-secondaryFormSubmit"]:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 #1B1B1B!important}
.stubs{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px} .stubs span{font-family:'Courier New',monospace;font-size:12px;
 border:1.5px solid #1B1B1B;border-left:6px solid #F2C230;padding:5px 9px;background:#fff}
</style>"""


def _sparkline(table: pd.DataFrame) -> str:
    if "month" not in table.columns or len(table) < 4:
        return ""
    num = [c for c in table.columns if c != "month" and pd.api.types.is_numeric_dtype(table[c])]
    if not num:
        return ""
    d = table.iloc[::-1] if len(table) > 1 and pd.to_datetime(table.month.iloc[0], format="%b %Y", errors="coerce") > \
        pd.to_datetime(table.month.iloc[-1], format="%b %Y", errors="coerce") else table
    v = pd.to_numeric(d[num[0]], errors="coerce").ffill().fillna(0).tolist()
    lo, hi = min(v), max(v)
    pts = " ".join(f"{10 + i * 620 / max(1, len(v) - 1):.1f},{70 - (x - lo) / ((hi - lo) or 1) * 56:.1f}" for i, x in enumerate(v))
    return (f"<div class='lbl'>{html.escape(num[0].replace('_', ' '))}, {html.escape(str(d.month.iloc[0]))} → "
            f"{html.escape(str(d.month.iloc[-1]))}</div><svg viewBox='0 0 640 80' width='100%'><polyline points='{pts}' "
            f"fill='none' stroke='#BC002D' stroke-width='3'/><text x='634' y='14' text-anchor='end' font-size='12'>max {hi:g}</text>"
            f"<text x='634' y='78' text-anchor='end' font-size='12'>min {lo:g}</text></svg>")


def ask():
    header(11, "Ask", "Ask the counter.",
           "Drop a coin or fill in the slip. Your question becomes a safe, read-only database query, and the answer "
           "is printed on a receipt with the exact query used. It knows prices, food, the RBI, gold, the Nifty and "
           "the story behind every turning point. It will not give investment advice.")
    if "ask_status" not in st.session_state:
        st.session_state["ask_status"] = llm.gemini_status()
    status, msg = st.session_state["ask_status"]
    lamp = {"ok": ("#35D07F", "GEMINI LINE OPEN"), "off": ("#888", "BUILT-IN ANSWERS"), "error": ("#FF3B3B", "GEMINI LINE DOWN")}[status]
    n = st.session_state.get("ask_n", 0)
    st.markdown(COIN_CSS + f"""<div class="counter"><div class="sign"><b>INFLATION LINE · COUNTER 11</b>
<span class="lamp"><i style="background:{lamp[0]};box-shadow:0 0 10px {lamp[0]}"></i>{lamp[1]}</span>
<div class="token"><small>NOW SERVING</small>{n:04d}</div></div><div class="glass"></div></div><div class="ledge"></div>""",
                unsafe_allow_html=True)
    if status != "ok":
        c1, c2 = st.columns([4, 1])
        c1.warning(msg + ("" if status == "error" else " Add GEMINI_API_KEY to .streamlit/secrets.toml and restart the app."))
        if c2.button("Check again", width="stretch"):
            st.session_state.pop("ask_status", None)
            st.rerun()
    st.markdown("<div class='label'>Drop a coin</div>", unsafe_allow_html=True)
    with st.container(key="coins"):
        pick = st.pills("Coins", COINS, selection_mode="single", label_visibility="collapsed", key="coin")
    with st.container(key="slip"), st.form("slipform", clear_on_submit=False, border=False):
        st.markdown(f"<div class='slip'><div class='h'><span>QUESTION SLIP</span><span>No. {n + 1:04d}</span></div>",
                    unsafe_allow_html=True)
        typed = st.text_input("Your question", max_chars=300, label_visibility="collapsed",
                              placeholder="e.g. Which month had the highest food inflation?")
        go = st.form_submit_button("Hand it to the counter ➜")
        st.markdown("</div>", unsafe_allow_html=True)
    qtext = typed.strip() if go and typed.strip() else (pick if pick and st.session_state.get("last_coin") != pick else None)
    if pick:
        st.session_state["last_coin"] = pick
    if qtext:
        with st.spinner("Printing your receipt ..."):
            try:
                res = llm.ask(qtext)
            except Exception as e:
                st.error(f"Could not answer: {e}")
                return
        st.session_state["ask_n"] = n + 1
        st.session_state["ask_last"] = (qtext, res, n + 1, datetime.now().strftime("%d %b %Y %H:%M"))
        st.session_state.setdefault("ask_hist", []).insert(0, qtext)
    if "ask_last" not in st.session_state:
        return
    qtext, res, tok, when = st.session_state["ask_last"]
    tbl = res["table"].head(24)
    head = "".join(f"<th>{html.escape(str(c).replace('_', ' '))}</th>" for c in tbl.columns)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(v)[:160])}</td>" for v in row) + "</tr>"
                   for row in tbl.itertuples(index=False))
    advice = (res.get("note") or "").startswith("Advice")
    stamp = (("ADVICE DECLINED", "#BC002D") if advice else ("ANSWERED BY GEMINI", "#2F7D4F") if res["source"] == "gemini"
             else ("BUILT-IN ANSWER", "#2B6CB0"))
    st.markdown(f"""<div class="receipt">
<div class="stamp" style="color:{stamp[1]};border-color:{stamp[1]}">{stamp[0]}</div>
<div class="c" style="font-weight:700;letter-spacing:3px">INFLATION LINE · COUNTER 11</div>
<div class="c" style="font-size:12px;color:#5E5850">TOKEN {tok:04d} · {when} · MoSPI · RBI · NSE data, read-only</div><hr>
<div class="lbl">YOU ASKED</div><div style="margin-bottom:10px">{html.escape(qtext)}</div>
<div class="lbl">ANSWER</div><div class="ans">{html.escape(res['answer'])}</div>
{_sparkline(tbl)}
<table class="rcpt" style="width:100%;border-collapse:collapse"><tr style="border-bottom:1px solid #1B1B1B">{head}</tr>{body}</table>
<hr><div style="font-size:11px;color:#5E5850;word-break:break-word">QUERY: {html.escape(res['sql'])}</div>
<div style="font-size:11px;color:#5E5850;margin-top:6px">{html.escape(res.get('note') or '')}</div>
<div class="c" style="margin-top:14px;font-weight:700;letter-spacing:2px">THANK YOU · DATA, NOT ADVICE</div></div>""",
                unsafe_allow_html=True)
    hist = st.session_state.get("ask_hist", [])[:6]
    if len(hist) > 1:
        st.markdown("<div class='label' style='margin-top:18px'>Earlier counterfoils</div><div class='stubs'>" +
                    "".join(f"<span>{html.escape(h[:60])}</span>" for h in hist[1:]) + "</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ toolkit
@st.cache_data(show_spinner=False)
def _index():
    h = q("SELECT date, linked_index FROM headline WHERE linked_index IS NOT NULL ORDER BY date")
    return pd.DataFrame({"GEN": h.linked_index.values}, index=pd.to_datetime(h.date))


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _month_pick(col, label, key, default, first, last):
    col.markdown(f"<div class='label' style='margin-bottom:4px'>{label}</div>", unsafe_allow_html=True)
    a, b = col.columns([1.4, 1])
    years = list(range(first.year, last.year + 1))
    y = b.selectbox("Year", years, index=years.index(default.year), key=key + "y", label_visibility="collapsed")
    m = a.selectbox("Month", MONTHS, index=default.month - 1, key=key + "m", label_visibility="collapsed")
    return pd.Timestamp(year=y, month=MONTHS.index(m) + 1, day=1)


def toolkit():
    header(10, "Toolkit", "Did your pay rise beat inflation?",
           "A raise only counts if it grew faster than prices. Type in what you earned before and what you earn "
           "now, and see your raise after prices, and the salary you'd need just to stay where you were.")
    w = _index()
    first, last = w["GEN"].dropna().index[0], w["GEN"].dropna().index[-1]
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    c1, gap, c2 = st.columns([1, 0.08, 1])
    c1.markdown("<div class='label'>Before</div>", unsafe_allow_html=True)
    old = c1.number_input("Old monthly salary (₹)", min_value=1000, max_value=10_000_000, value=30000, step=1000)
    when_old = _month_pick(c1, "Since", "o", pd.Timestamp(year=last.year - 3, month=last.month, day=1), first, last)
    c2.markdown("<div class='label'>Now</div>", unsafe_allow_html=True)
    new = c2.number_input("New monthly salary (₹)", min_value=1000, max_value=10_000_000, value=36000, step=1000)
    when_new = _month_pick(c2, "As of", "n", last, first, last)
    when_old, when_new = min(when_old, last), min(when_new, last)
    try:
        r = tools.raise_check(w, old, when_old, new, when_new)
    except ValueError as e:
        st.warning(str(e))
        return
    real, good = r["real"], r["real"] >= 0
    colour = "#2F7D4F" if good else "#BC002D"
    verdict = ("Yes. Your raise beat inflation." if real >= 0.5 else
               "Just about. Your raise only kept up with prices." if real > -0.5 else
               "No. Prices rose faster than your pay.")
    span = f"{when_old:%b %Y} to {when_new:%b %Y}"
    bar_max = max(r["nominal"], r["price_rise"], 1)
    bars = "".join(
        f"<div style='display:flex;align-items:center;gap:12px;margin:8px 0'><div style='width:150px;font-size:13px'>{lbl}</div>"
        f"<div style='flex:1;background:#EFE8DC;border-radius:4px;height:22px'><div style='width:{max(v, 0) / bar_max * 100:.1f}%;"
        f"height:100%;background:{c};border-radius:4px'></div></div><div style='width:70px;text-align:right;font-weight:700'>{v:+.1f}%</div></div>"
        for lbl, v, c in [("Your pay grew", r["nominal"], "#1B1B1B"), ("Prices grew", r["price_rise"], "#BC002D")])
    st.markdown(f"""
<div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:26px;align-items:start">
<div><div class="label">Your raise after prices · {span}</div>
<div class="big" style="color:{colour}">{real:+.1f}<small>%</small></div>
<div class="say" style="margin-top:14px"><b>{verdict}</b> To buy the same things as in {when_old:%B %Y}, you'd need
<b>₹{r['needed']:,.0f}</b> a month in {when_new:%B %Y}. You earn ₹{new:,.0f}, which is
<b>₹{abs(r['gap']):,.0f} {'more' if r['gap'] >= 0 else 'less'}</b> than that.</div></div>
<div><div class="label">Pay vs prices, same period</div>{bars}
<p style="font-size:13px;color:#5E5850;margin-top:14px;line-height:1.55">Prices = India's overall consumer prices
(CPI, all items). Your own costs can rise faster or slower; try <a href="/your-inflation" target="_self">Your
inflation</a> to check yours. Monthly salary in hand, before or after tax, as long as both numbers are the same kind.</p></div></div>""",
                unsafe_allow_html=True)
    foot(f"MoSPI CPI (General Index, combined), {first:%b %Y} to {last:%b %Y}; base 2012 joined to the new base-2024 "
         "series in Jan 2025. Real raise = new salary ÷ "
         "(old salary × price change) − 1.", "Index 10 · Toolkit")


# ------------------------------------------------------------------ newsroom
NEWS_FILE = Path(__file__).resolve().parents[2] / "data" / "news" / "news.json"


def _ago(iso, now):
    d = (now - datetime.fromisoformat(iso)).total_seconds()
    if d < 3600:
        return "just now"
    if d < 86400:
        return f"{int(d // 3600)} h ago"
    return f"{int(d // 86400)} d ago"


def newsroom():
    header(12, "Newsroom", "What the papers are saying.",
           "The latest inflation headlines from Indian news, collected automatically every two days. Click any "
           "headline to read the full story on the publisher's site.")
    try:
        data = json.loads(NEWS_FILE.read_text())
    except (OSError, ValueError):
        data = {"items": []}
    items = data.get("items") or []
    if not items:
        st.markdown("<div class='say' style='max-width:none'>The press hasn't run yet. Headlines appear here after the "
                    "<b>Newsroom headlines</b> job runs on GitHub (every two days, or by hand from the Actions tab). "
                    "</div>", unsafe_allow_html=True)
        return
    now = datetime.now(timezone.utc)
    lead, rest = items[0], items[1:24]

    def card(it, big=False):
        size = "30px" if big else "17px"
        return (f"<a href='{html.escape(it['link'])}' target='_blank' rel='noopener' style='text-decoration:none;color:#1B1B1B;"
                f"display:block;padding:14px 0;border-bottom:1px solid #E5DED2'>"
                f"<div class='label' style='color:#BC002D'>{html.escape(it['source'])} · {_ago(it['published'], now)}</div>"
                f"<div style=\"font-family:'Noto Serif Display',serif;font-weight:900;font-size:{size};line-height:1.2;"
                f"margin-top:6px\">{html.escape(it['title'])}</div></a>")

    cols = [rest[i::3] for i in range(3)]
    upd = datetime.fromisoformat(data["updated"]).strftime("%d %b %Y") if data.get("updated") else ""
    st.markdown(f"""
<div style="border-top:4px double #1B1B1B;border-bottom:1px solid #1B1B1B;padding:6px 0;display:flex;justify-content:space-between"
 class="label"><span>Inflation Line · Newsroom</span><span>Last edition: {upd}</span></div>
<div style="padding:8px 0 4px">{card(lead, True)}</div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:28px">
{''.join('<div>' + ''.join(card(it) for it in c) + '</div>' for c in cols)}</div>""", unsafe_allow_html=True)
    foot("Headlines and links via Google News search. Only titles are shown; stories belong to their publishers. "
         "These are today's news; the charts in this project use MoSPI data up to the latest file loaded.",
         "Index 12 · Newsroom")
