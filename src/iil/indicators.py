"""Inflation indicators, a composite Inflation Pressure Index and anomaly flags."""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL

from .config import GROUP_WEIGHTS, MAIN_SECTOR, RBI_TARGET, RBI_UPPER


def wide_index(long: pd.DataFrame, sector: str = MAIN_SECTOR) -> pd.DataFrame:
    w = long[long.sector == sector].pivot(index="date", columns="series_code", values="value")
    return w.sort_index().asfreq("MS")


def core_index(w: pd.DataFrame) -> pd.Series:
    """CPI excluding food & beverages and fuel & light (a common 'core' measure).

    Because the CPI is a fixed-weight index, removing two groups' weighted contribution
    from the general index leaves the index of everything else.
    """
    wf, wl = GROUP_WEIGHTS["G1"], GROUP_WEIGHTS["G5"]
    return (100 * w["GEN"] - wf * w["G1"] - wl * w["G5"]) / (100 - wf - wl)


def yoy(s: pd.Series) -> pd.Series:
    return 100 * (s / s.shift(12) - 1)


def build_indicators(long: pd.DataFrame) -> pd.DataFrame:
    w = wide_index(long)
    out = pd.DataFrame(index=w.index)
    out["headline_index"] = w["GEN"]
    out["core_index"] = core_index(w)
    out["headline_yoy"] = yoy(w["GEN"])
    out["food_yoy"] = yoy(w["CFPI"])
    out["fuel_yoy"] = yoy(w["G5"])
    out["food_group_yoy"] = yoy(w["G1"])
    out["clothing_yoy"] = yoy(w["G3"])
    out["housing_yoy"] = yoy(w["G4"])
    out["misc_yoy"] = yoy(w["G6"])
    out["core_yoy"] = yoy(out["core_index"])
    out["food_core_gap"] = out["food_yoy"] - out["core_yoy"]

    # Momentum: 3-month change of the seasonally adjusted index, annualised.
    stl = STL(np.log(w["GEN"]), period=12, robust=True).fit()
    sa = np.exp(stl.trend + stl.resid)
    out["headline_sa_index"] = sa
    out["momentum_3m_saar"] = 100 * ((sa / sa.shift(3)) ** 4 - 1)

    # Breadth: share of the 20 subgroups whose yearly inflation is above RBI's 6% upper band.
    subs = [c for c in w.columns if c.count(".") == 2]
    sub_yoy = yoy(w[subs])
    out["breadth_above_6"] = 100 * (sub_yoy > RBI_UPPER).sum(axis=1) / sub_yoy.notna().sum(axis=1)
    out.loc[sub_yoy.notna().sum(axis=1) == 0, "breadth_above_6"] = np.nan

    out["gap_to_target"] = out["headline_yoy"] - RBI_TARGET
    return out


PRESSURE_COMPONENTS = ["gap_to_target", "core_yoy", "momentum_3m_saar", "breadth_above_6"]


def pressure_index(ind: pd.DataFrame, components: list[str] | None = None) -> pd.DataFrame:
    """Inflation Pressure Index: equal-weight average of four standardised signals.

    Each component is turned into a z-score over the full sample, so 0 means 'normal for
    India since 2014', +1 means one standard deviation hotter than normal.
    A second version weights components by their first principal component; the two are
    compared as a robustness check.
    """
    components = components or PRESSURE_COMPONENTS
    comp = ind[components].dropna()
    z = (comp - comp.mean()) / comp.std(ddof=0)
    out = z.add_prefix("z_")
    out["pressure_index"] = z.mean(axis=1)

    cov = np.cov(z.T.values)
    vals, vecs = np.linalg.eigh(cov)
    pc1 = vecs[:, -1]
    pc1 = pc1 if pc1.sum() > 0 else -pc1
    weights = pc1 / pc1.sum()
    out["pressure_index_pca"] = z.values @ weights
    out["regime"] = pd.cut(out["pressure_index"], [-np.inf, -0.75, 0.75, np.inf],
                           labels=["Low pressure", "Normal", "High pressure"]).astype(str)
    out.attrs["pca_weights"] = dict(zip(components, np.round(weights, 3)))
    out.attrs["pca_share"] = float(vals[-1] / vals.sum())
    out.attrs["equal_vs_pca_corr"] = float(np.corrcoef(out["pressure_index"],
                                                       out["pressure_index_pca"])[0, 1])
    return out


def anomalies(long: pd.DataFrame, threshold: float = 3.5) -> pd.DataFrame:
    """Flag unusual month-on-month price moves in each subgroup.

    Seasonal patterns are removed by subtracting that subgroup's median move for the same
    calendar month, then a robust z-score (median and MAD) is computed.
    """
    w = wide_index(long)
    subs = [c for c in w.columns if c.count(".") == 2] + ["G2", "G4", "G5"]
    names = long.drop_duplicates("series_code").set_index("series_code")["series_name"]
    mom = 100 * w[subs].pct_change(fill_method=None)
    rows = []
    for code in subs:
        s = mom[code].dropna()
        seasonal = s.groupby(s.index.month).transform("median")
        dev = s - seasonal
        mad = (dev - dev.median()).abs().median()
        if mad == 0 or np.isnan(mad):
            continue
        rz = 0.6745 * (dev - dev.median()) / mad
        for d in rz[rz.abs() > threshold].index:
            rows.append({"date": d, "series_code": code, "series_name": names.get(code, code),
                         "mom_change": round(float(s[d]), 2),
                         "usual_for_month": round(float(seasonal[d]), 2),
                         "robust_z": round(float(rz[d]), 2),
                         "direction": "spike" if rz[d] > 0 else "drop"})
    return pd.DataFrame(rows).sort_values(["date", "robust_z"], ascending=[False, False])


def momentum(index: pd.Series) -> pd.Series:
    """3-month change of the seasonally adjusted index, annualised (%)."""
    stl = STL(np.log(index.dropna()), period=12, robust=True).fit()
    sa = np.exp(stl.trend + stl.resid)
    return 100 * ((sa / sa.shift(3)) ** 4 - 1)
