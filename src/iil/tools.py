"""Toolkit: "Did my raise beat inflation?" as plain functions on the CPI index, so it is easy to test."""
from __future__ import annotations

import pandas as pd

def index_table(cpi: pd.DataFrame) -> pd.DataFrame:
    """cpi rows (date, series_code, value) -> wide table, one column per series, monthly."""
    return cpi.pivot(index="date", columns="series_code", values="value").sort_index()


def level(w: pd.DataFrame, code: str, when: pd.Timestamp) -> float:
    s = w[code].dropna()
    s = s[s.index <= when]
    if s.empty:
        raise ValueError("No price data for that date.")
    return float(s.iloc[-1])


def raise_check(w, old_salary, old_when, new_salary, new_when):
    """Did a pay rise beat overall prices between two months?"""
    if old_salary <= 0 or new_salary <= 0:
        raise ValueError("Salaries must be above zero.")
    if new_when <= old_when:
        raise ValueError("The new salary must be after the old one.")
    price = level(w, "GEN", new_when) / level(w, "GEN", old_when)
    needed = old_salary * price
    nominal = new_salary / old_salary - 1
    real = new_salary / needed - 1
    return {"price_rise": 100 * (price - 1), "nominal": 100 * nominal, "real": 100 * real,
            "needed": needed, "gap": new_salary - needed}
