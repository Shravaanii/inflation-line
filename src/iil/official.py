"""Official MoSPI figures for Feb 2024 - Nov 2026, joined to the detailed 2013-2024 data.

India changed its CPI on 12 Feb 2026: base 2012=100 until Dec 2025, base 2024=100 (new basket) from Jan 2026.
* `headline_table` shows the official rate exactly as it was published each month.
* `linked_index` is one continuous index for things that need price levels (forecasts, the raise checker,
  gold in real terms). It follows the old series to Dec 2024 and the new series from Jan 2025, joined at
  Jan 2025, so every 2026 year-on-year rate computed from it equals the official one.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DIR = Path(__file__).resolve().parents[2] / "data" / "official"
NEW_SERIES_FROM = pd.Timestamp("2026-01-01")


def _csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DIR / name)


def _month(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s + "-01")


def linked_index(detail_gen: pd.Series) -> pd.Series:
    """detail_gen: old-series General index (Combined) from the detailed file, monthly, to Jan 2024."""
    old = _csv("old_series_general.csv")
    old = pd.Series(old["index"].values, index=_month(old["month"]))
    old = pd.concat([detail_gen[detail_gen.index < old.index[0]], old]).sort_index()
    new = _csv("new_series_general.csv")
    new = pd.Series(new["index"].values, index=_month(new["month"]))
    join = pd.Timestamp("2025-01-01")
    scaled = new[new.index >= join] * old[join] / new[join]
    return pd.concat([old[old.index < join], scaled]).rename("index")


def headline_table(detail: pd.DataFrame) -> pd.DataFrame:
    """Official headline and food inflation, Jan 2014 - Nov 2026.

    detail: indicators table (date index) from the detailed file, with headline_yoy and food_yoy, to Jan 2024."""
    a = detail[["headline_yoy", "food_yoy"]].dropna().copy()
    a["series"] = "base 2012"
    b = _csv("headline_food_2024_2025.csv")
    b.index = _month(b.pop("month"))
    b["series"] = "base 2012"
    g = _csv("new_series_general.csv").dropna(subset=["yoy"])
    f = _csv("new_series_food.csv")
    c = pd.DataFrame({"headline_yoy": g["yoy"].values}, index=_month(g["month"]))
    c["food_yoy"] = pd.Series(f["food_yoy"].values, index=_month(f["month"]))
    c["series"] = "base 2024"
    out = pd.concat([a[a.index < b.index[0]], b, c]).sort_index()
    out.index.name = "date"
    return out


def divisions() -> pd.DataFrame:
    d = _csv("divisions_2026.csv")
    d["date"] = _month(d.pop("month"))
    return d


def new_general() -> pd.DataFrame:
    g = _csv("new_series_general.csv")
    g["date"] = _month(g.pop("month"))
    return g


def top_items() -> pd.DataFrame:
    t = _csv("top_items_2026.csv")
    t["date"] = _month(t.pop("month"))
    return t


def repo_rate() -> pd.DataFrame:
    r = _csv("repo_rate.csv")
    r["date"] = pd.to_datetime(r["date"])
    r["note"] = r["note"].fillna("")
    return r


def repo_monthly(months: pd.DatetimeIndex) -> pd.Series:
    """Repo rate in force at the end of each month."""
    r = repo_rate().set_index("date")["repo_rate"]
    ends = months + pd.offsets.MonthEnd(0)
    return pd.Series([r[r.index <= e].iloc[-1] if (r.index <= e).any() else None for e in ends], index=months)


def nifty() -> pd.DataFrame:
    n = _csv("nifty_year_end.csv")
    n["return_pct"] = n["close"].pct_change() * 100
    n["note"] = n["note"].fillna("")
    return n.dropna(subset=["return_pct"])
