"""Gold vs inflation.

Inputs (in data/gold/):
* gold_usd_monthly.csv: World Bank Pink Sheet gold price, US$ per troy ounce (via the
  open "gold-prices" dataset, public domain).
* inr_per_usd_monthly.csv: rupees per US dollar, Federal Reserve H.10 via FRED.

The rupee gold price is the international price converted to rupees per 10 grams. It does
not include India's import duty, GST or making charges, so jewellers' prices are higher.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ROOT

GOLD_DIR = ROOT / "data" / "gold"
GRAMS_PER_TROY_OUNCE = 31.1035


def load() -> pd.DataFrame | None:
    g, f = GOLD_DIR / "gold_usd_monthly.csv", GOLD_DIR / "inr_per_usd_monthly.csv"
    if not (g.exists() and f.exists()):
        return None
    gold = pd.read_csv(g)
    gold.columns = [c.strip().lower() for c in gold.columns]
    gold["date"] = pd.to_datetime(gold["date"]).dt.to_period("M").dt.to_timestamp()
    fx = pd.read_csv(f)
    fx["date"] = pd.to_datetime(fx["date"]).dt.to_period("M").dt.to_timestamp()
    d = gold.rename(columns={"price": "usd_per_oz"}).merge(fx, on="date", how="inner")
    d = d[d.date >= "2012-01-01"].dropna().drop_duplicates("date").sort_values("date")
    d["inr_per_10g"] = d.usd_per_oz * d.inr_per_usd / GRAMS_PER_TROY_OUNCE * 10
    return d.reset_index(drop=True)


def with_cpi(gold: pd.DataFrame, cpi_index: pd.Series) -> pd.DataFrame:
    """Join gold with the CPI index and work out real (inflation-adjusted) values."""
    d = gold.set_index("date").join(cpi_index.rename("cpi"), how="left")
    d["gold_yoy"] = 100 * (d.inr_per_10g / d.inr_per_10g.shift(12) - 1)
    return d.reset_index()


def growth_table(d: pd.DataFrame) -> pd.DataFrame:
    """For every start year: what ₹10,000 became in gold vs what it could still buy as cash,
    measured at the last month where both gold and CPI exist."""
    both = d.dropna(subset=["cpi"])
    end = both.iloc[-1]
    rows = []
    for y in sorted(both.date.dt.year.unique()):
        s = both[both.date.dt.year == y].iloc[0]
        if s.date >= end.date:
            continue
        gold_val = 10000 * end.inr_per_10g / s.inr_per_10g
        cash_real = 10000 * s.cpi / end.cpi          # cash kept in a piggy bank, in start-year rupees
        gold_real = gold_val * s.cpi / end.cpi        # gold value in start-year rupees
        rows.append({"start": s.date, "end": end.date, "gold_value": gold_val,
                     "gold_real": gold_real, "cash_real": cash_real,
                     "price_rise_pct": 100 * (end.cpi / s.cpi - 1),
                     "gold_rise_pct": 100 * (end.inr_per_10g / s.inr_per_10g - 1)})
    return pd.DataFrame(rows)


def yearly(d: pd.DataFrame) -> pd.DataFrame:
    """Calendar-year change in gold (Dec to Dec, or latest month for the current year)."""
    y = d.set_index("date").inr_per_10g.resample("YE").last()
    out = pd.DataFrame({"year": y.index.year, "gold_change_pct": 100 * y.pct_change()}).dropna()
    last = d.date.iloc[-1]
    out["partial"] = (out.year == last.year) & (last.month < 12)
    return out.reset_index(drop=True)


def facts(d: pd.DataFrame, gt: pd.DataFrame) -> dict:
    yr = yearly(d)
    best, worst = yr.loc[yr.gold_change_pct.idxmax()], yr.loc[yr.gold_change_pct.idxmin()]
    pick = gt[gt.start.dt.year == 2014]
    first = (pick.iloc[0] if len(pick) else gt.iloc[0]) if len(gt) else None
    return {
        "gold_latest_month": f"{d.date.iloc[-1]:%B %Y}",
        "gold_latest_inr_10g": round(float(d.inr_per_10g.iloc[-1])),
        "gold_best_year": int(best.year), "gold_best_year_pct": round(float(best.gold_change_pct), 1),
        "gold_worst_year": int(worst.year), "gold_worst_year_pct": round(float(worst.gold_change_pct), 1),
        "gold_vs_prices_window": f"{first.start:%b %Y}-{first.end:%b %Y}" if first is not None else None,
        "gold_rise_pct_window": round(float(first.gold_rise_pct), 1) if first is not None else None,
        "price_rise_pct_window": round(float(first.price_rise_pct), 1) if first is not None else None,
    }
