"""Cached, read-only data access for the app, and the data each illustrated panel needs."""
from __future__ import annotations

import json

import duckdb
import numpy as np
import pandas as pd
import streamlit as st

from . import llm
from .config import DB_PATH

from .events import EVENTS

DIV_SHORT = {1: "Food & drinks", 2: "Paan & tobacco", 3: "Clothing & shoes", 4: "Housing & fuel",
             5: "Household goods", 6: "Health", 7: "Transport", 8: "Phone & internet", 9: "Recreation",
             10: "Education", 11: "Eating out", 13: "Personal care & misc."}
DIV_NOTES = {1: "Cereals, milk, vegetables, fruit, pulses, oils, sugar, spices and drinks.",
             4: "Rent, electricity, cooking gas and other household fuels.",
             7: "Petrol, diesel, vehicles, bus, train and air fares.",
             8: "Mobile and internet plans, phones.",
             11: "Restaurants, dhabas, canteens, hotels.",
             13: "Toiletries, gold and silver jewellery, insurance and other services. Jewellery pushed this up in 2026."}
ANOMALY_CONTEXT = {("Vegetables", "2023-07"): "Heat and heavy rain cut tomato supply.",
                   ("Fuel and light", "2023-09"): "LPG cylinder prices were cut by Rs 200 at the end of August 2023."}


def db_ready() -> bool:
    return DB_PATH.exists()


@st.cache_data(show_spinner=False)
def q(sql: str) -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def has_table(name: str) -> bool:
    return bool(len(q(f"SELECT 1 FROM information_schema.tables WHERE table_name = '{name}'")))


@st.cache_data(show_spinner=False)
def meta() -> dict:
    return json.loads(q("SELECT json FROM meta").iloc[0, 0])


@st.cache_data(show_spinner=False)
def facts() -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        return llm.build_facts(con)
    finally:
        con.close()


def _r(x, d=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)


@st.cache_data(show_spinner=False)
def monthly() -> pd.DataFrame:
    """Official headline and food inflation, Jan 2014 - latest (old series to Dec 2025, new from Jan 2026)."""
    return q("SELECT * FROM headline WHERE headline_yoy IS NOT NULL ORDER BY date")


@st.cache_data(show_spinner=False)
def month_extra() -> list:
    """Per month: [month, fastest riser, its inflation, food, second value, label of second value]."""
    old = q("""WITH r AS (SELECT date, series_name, yoy, row_number() OVER (PARTITION BY date ORDER BY yoy DESC) k
                          FROM subgroup_yoy)
               SELECT r.date, r.series_name, r.yoy, i.core_yoy FROM r JOIN indicators i ON i.date = r.date
               WHERE k = 1 ORDER BY r.date""")
    riser = {d: (n, y, c) for d, n, y, c in old.itertuples(index=False)}
    top = q("SELECT date, item, yoy FROM top_items_2026 WHERE side='high' AND rank=1")
    riser.update({d: (n, y, None) for d, n, y in top.itertuples(index=False)})
    rows = []
    for d, f, nf in monthly()[["date", "food_yoy", "nonfood_yoy"]].itertuples(index=False):
        n, y, c = riser.get(d, (None, None, None))
        second, lab = (c, "Core") if c is not None and not pd.isna(c) else ((nf, "Non-food") if not pd.isna(nf) else (None, None))
        rows.append([f"{d:%Y-%m}", n, _r(y, 1), _r(f), _r(second), lab])
    return rows


def _events(latest: str, values: dict) -> list:
    out = []
    for e in EVENTS:
        m = latest if e["month"] == "LATEST" else e["month"]
        if m in values:
            out.append({**e, "month": m, "value": values[m]})
    return out


@st.cache_data(show_spinner=False)
def series_data() -> dict:
    ind = monthly()
    S = [[f"{d:%Y-%m}", _r(v)] for d, v in zip(ind.date, ind.headline_yoy)]
    vals = dict(S)
    ev = _events(S[-1][0], vals)
    ST = [[e["month"], e["name"], e["short"], e["value"]] for e in ev]
    return {"S": S, "ST": ST, "EVS": ev, "MX": month_extra(), "NEW": "2026-01"}


@st.cache_data(show_spinner=False)
def needle_data() -> dict:
    d = series_data()
    h = monthly()
    first = next(s[0] for s in d["S"] if s[0] >= "2015-01")
    years = sorted({s[0][:4] for s in d["S"] if s[0] >= "2015-01"})
    ticks = [mname(first)] + years[2:-1:3] + [mname(d["S"][-1][0])]
    repo = {f"{dt:%Y-%m}": _r(r) for dt, r in zip(h.date, h.repo_rate)}
    dec = q("SELECT date, repo_rate, change_bps, note FROM repo_decisions ORDER BY date")
    decisions = [[f"{dt:%Y-%m-%d}", float(r), int(c), n] for dt, r, c, n in dec.itertuples(index=False)]
    return {**d, "REPO": repo, "DEC": decisions, "ticks": {"nticks": ticks}}


@st.cache_data(show_spinner=False)
def needle_stats() -> dict:
    h = monthly()
    last = h.iloc[-1]
    above = h.headline_yoy > 6
    run = 0
    for v in above[::-1]:
        if not v:
            break
        run += 1
    since = h[h.date >= "2016-10-01"]  # inflation targeting with the MPC
    repo_now = float(q("SELECT repo_rate FROM repo_decisions ORDER BY date DESC LIMIT 1").iloc[0, 0])
    return {"latest": f"{last.date:%B %Y}", "headline": float(last.headline_yoy), "repo": repo_now,
            "real": repo_now - float(last.headline_yoy), "months_above": int((since.headline_yoy > 6).sum()),
            "months_below": int((since.headline_yoy < 2).sum()), "months": len(since),
            "months_in_band": int(((since.headline_yoy >= 2) & (since.headline_yoy <= 6)).sum()),
            "run_above": run, "avg": float(since.headline_yoy.mean())}


@st.cache_data(show_spinner=False)
def reins_data() -> dict:
    ind = monthly()
    yr = ind.assign(y=ind.date.dt.year).groupby("y")
    counts = yr.size()
    YA = [[f"{y}{'*' if counts[y] < 12 else ''}", _r(v)] for y, v in yr.headline_yoy.mean().items() if counts[y] >= 6]
    old = q("""WITH a AS (SELECT strftime(date,'%Y') y, series_name, avg(yoy) v, count(*) n FROM subgroup_yoy GROUP BY 1,2),
                    r AS (SELECT *, row_number() OVER (PARTITION BY y ORDER BY v DESC) k FROM a WHERE n >= 12)
               SELECT y, series_name, round(v,1) FROM r WHERE k = 1 ORDER BY y""").values.tolist()
    top = q("""SELECT strftime(date,'%Y') y, item, round(avg(yoy),1) v, count(*) n FROM top_items_2026
               WHERE side='high' GROUP BY 1,2 ORDER BY n DESC, v DESC LIMIT 1""").values.tolist()
    YX = old + [[t[0], t[1], t[2]] for t in top]
    core = q("SELECT strftime(date,'%Y') y, avg(core_yoy) c, count(*) n FROM indicators WHERE core_yoy IS NOT NULL GROUP BY 1")
    core = {y: c for y, c, n in core.itertuples(index=False) if n >= 12}
    YF = [[str(y), _r(f), _r(core.get(str(y)))] for y, f in yr.food_yoy.mean().items()]
    ev = {}
    for e in EVENTS:
        y = (f"{ind.date.iloc[-1]:%Y}" if e["month"] == "LATEST" else e["month"][:4])
        ev[y + ("*" if counts.get(int(y), 12) < 12 else "")] = f'{e["name"]}: {e["short"]}'
    n = q("SELECT year, return_pct, close, partial FROM nifty_yearly ORDER BY year")
    avg = dict(zip(yr.headline_yoy.mean().index, yr.headline_yoy.mean()))
    NIFTY = [[str(y), _r(r, 1), _r(c, 0), bool(p), _r(r - avg.get(y, np.nan), 1)]
             for y, r, c, p in n.itertuples(index=False) if y in avg]
    labels = [a[0].replace("*", "") for a in YA]
    ticks = [labels[0], labels[len(labels) // 3], labels[2 * len(labels) // 3], labels[-1] + " so far"]
    return {"YA": YA, "YX": YX, "YF": YF, "EV": ev, "NIFTY": NIFTY, "ticks": {"rticks": ticks}}


@st.cache_data(show_spinner=False)
def basket_data() -> dict:
    d = q("SELECT * FROM divisions_2026 ORDER BY date, code")
    g = q("SELECT date, headline_yoy FROM headline WHERE series='base 2024'")
    head = {f"{dt:%Y-%m}": _r(v) for dt, v in g.itertuples(index=False)}
    months, gy = [], {}
    for dt, part in d.groupby("date"):
        m = f"{dt:%Y-%m}"
        months.append(m)
        gy[m] = {str(c): [_r(y), _r(ct, 3)] for c, y, ct in part[["code", "yoy", "contribution_pts"]].itertuples(index=False)}
    first = d[d.date == d.date.min()]
    groups = {str(c): {"name": n, "short": DIV_SHORT.get(c, n), "weight": float(w), "note": DIV_NOTES.get(c, "")}
              for c, n, w in first[["code", "division", "weight"]].itertuples(index=False)}
    t = q("SELECT date, side, rank, item, yoy FROM top_items_2026 ORDER BY date, side, rank")
    sy = {}
    for dt, part in t.groupby("date"):
        hi = part[part.side == "high"].sort_values("rank")
        lo = part[part.side == "low"].sort_values("rank")
        sy[f"{dt:%Y-%m}"] = [[n, _r(v)] for n, v in zip(hi.item, hi.yoy)] + [[n, _r(v)] for n, v in zip(lo.item, lo.yoy)]
    return {"months": months, "gy": gy, "head": head, "sy": sy, "groups": groups}


@st.cache_data(show_spinner=False)
def shocks_data() -> dict:
    a = q("SELECT date, series_name, mom_change, usual_for_month, robust_z FROM anomalies ORDER BY date")
    rows = [[f"{d:%Y-%m}", n, _r(m, 2), _r(u, 2), _r(z, 2), ANOMALY_CONTEXT.get((n, f"{d:%Y-%m}"), "")]
            for d, n, m, u, z in a.itertuples(index=False)]
    cats = (a.groupby("series_name").robust_z.apply(lambda z: z.abs().max()).sort_values(ascending=False).index.tolist())
    end = a.date.max()
    recent = [i for i, r in enumerate(rows) if pd.Timestamp(r[0] + "-01") > end - pd.DateOffset(months=36)]
    top, seen = [], set()   # biggest gap from the usual move, one per category
    for i in sorted(recent, key=lambda i: -abs(rows[i][2] - rows[i][3])):
        if rows[i][1] not in seen:
            top.append(i); seen.add(rows[i][1])
        if len(top) == 5:
            break
    start = f"{a.date.min() - pd.DateOffset(months=6):%Y-%m}"
    return {"an": rows, "cats": cats, "top": top, "start": start, "end": f"{end + pd.DateOffset(months=3):%Y-%m}",
            "height": 120 + len(cats) * 24 + 190}


@st.cache_data(show_spinner=False)
def item_extremes() -> pd.DataFrame:
    return q("SELECT date, side, rank, item, yoy FROM top_items_2026 ORDER BY date, side, rank")


@st.cache_data(show_spinner=False)
def gold_data() -> dict | None:
    if not has_table("gold"):
        return None
    g = q("SELECT date, inr_per_10g, cpi FROM gold ORDER BY date")
    base = g[g.date == "2014-01-01"]
    if not len(base):
        return None
    gb, cb = float(base.inr_per_10g.iloc[0]), float(base.cpi.iloc[0])
    g = g[g.date >= "2014-01-01"]
    lines = [[f"{d:%Y-%m}", _r(100 * v / gb, 1), None if pd.isna(c) else _r(100 * c / cb, 1), _r(v, 0)]
             for d, v, c in g.itertuples(index=False)]
    gt = q("SELECT * FROM gold_growth ORDER BY start")
    growth = [{"start": f"{r.start:%Y-%m}", "end": f"{r.end:%Y-%m}", "gold_value": float(r.gold_value),
               "gold_real": float(r.gold_real), "cash_real": float(r.cash_real),
               "price_rise_pct": float(r.price_rise_pct), "gold_rise_pct": float(r.gold_rise_pct)}
              for r in gt.itertuples()]
    return {"lines": lines, "growth": growth}


@st.cache_data(show_spinner=False)
def forecast_data() -> dict:
    ind = monthly().tail(36)
    hist = [[f"{d:%Y-%m}", _r(h), _r(f), _r(nf)] for d, h, f, nf in
            zip(ind.date, ind.headline_yoy, ind.food_yoy, ind.nonfood_yoy)]
    fc = q("SELECT date, forecast_yoy, lower_80, upper_80 FROM forecasts WHERE is_best ORDER BY h")
    allm = monthly().set_index("date").headline_yoy
    rows = []
    for d, f, lo, hi in fc.itertuples(index=False):
        ago = allm.get(d - pd.DateOffset(years=1), np.nan)
        rows.append([f"{d:%Y-%m}", _r(f), _r(lo), _r(hi), _r(ago)])
    return {"hist": hist, "fc": rows}


def mname(m: str) -> str:
    return pd.Timestamp(m + "-01").strftime("%b %Y")
