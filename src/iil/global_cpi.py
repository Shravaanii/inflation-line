"""Global tab: inflation across major economies, compared with India.

Input: one CSV downloaded from FRED (fredgraph.csv) holding OECD Main Economic Indicators
monthly CPI series named <ISO3>CPIALLMINMEI (index, 2015=100). Put it in data/global/.
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import grangercausalitytests

from .config import ROOT

warnings.filterwarnings("ignore")
GLOBAL_DIR = ROOT / "data" / "global"

# Country name, central-bank inflation target (%), and region. Targets are the stated
# headline CPI targets (or band midpoints) as of 2025; the US Fed formally targets PCE.
COUNTRIES = {
    "USA": ("United States", 2.0, "Advanced"), "GBR": ("United Kingdom", 2.0, "Advanced"),
    "DEU": ("Germany", 2.0, "Advanced"), "FRA": ("France", 2.0, "Advanced"),
    "ITA": ("Italy", 2.0, "Advanced"), "JPN": ("Japan", 2.0, "Advanced"),
    "CAN": ("Canada", 2.0, "Advanced"), "KOR": ("South Korea", 2.0, "Advanced"),
    "CHN": ("China", 3.0, "Emerging"), "BRA": ("Brazil", 3.0, "Emerging"),
    "ZAF": ("South Africa", 4.5, "Emerging"), "IDN": ("Indonesia", 2.5, "Emerging"),
    "MEX": ("Mexico", 3.0, "Emerging"), "IND": ("India", 4.0, "Emerging"),
}


def find_file(folder: Path | None = None) -> Path | None:
    folder = folder or GLOBAL_DIR
    files = sorted(folder.glob("*.csv")) if folder.exists() else []
    return files[-1] if files else None


def read_fred(path: Path) -> tuple[pd.DataFrame, list[dict]]:
    """Return (wide index table: month x ISO3, quality checks)."""
    checks = []
    df = pd.read_csv(path)
    date_col = next((c for c in df.columns if c.lower() in ("observation_date", "date")), None)
    if date_col is None:
        raise ValueError(f"{path.name}: no DATE/observation_date column")
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.set_index(date_col).sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")  # FRED writes '.' or blanks for missing
    df.columns = [c[:3] if c.endswith("CPIALLMINMEI") else c for c in df.columns]
    known = [c for c in df.columns if c in COUNTRIES]
    unknown = [c for c in df.columns if c not in COUNTRIES]
    checks.append({"check": "Global: recognised country series", "status": "pass" if known else "fail",
                   "detail": f"{len(known)} countries: {', '.join(known)}"
                             + (f"; ignored columns {unknown}" if unknown else "")})
    df = df[known]
    df = df[~df.index.duplicated(keep="last")].asfreq("MS")
    last = df.apply(lambda s: s.last_valid_index())
    stale = last[last < last.max() - pd.DateOffset(months=6)]
    checks.append({"check": "Global: series are up to date", "status": "pass" if stale.empty else "warn",
                   "detail": f"latest month {last.max():%b %Y}"
                             + ("" if stale.empty else "; stopped earlier: "
                                + ", ".join(f"{k} ({v:%b %Y})" for k, v in stale.items()))})
    inner_gaps = {c: int(df[c].loc[df[c].first_valid_index():df[c].last_valid_index()].isna().sum())
                  for c in df}
    bad = {k: v for k, v in inner_gaps.items() if v}
    checks.append({"check": "Global: no gaps inside series", "status": "pass" if not bad else "warn",
                   "detail": "no gaps" if not bad else f"gaps filled by interpolation: {bad}"})
    df = df.apply(lambda s: s.interpolate(limit_area="inside"))
    return df, checks


def yoy(df: pd.DataFrame) -> pd.DataFrame:
    return 100 * (df / df.shift(12) - 1)


def momentum(s: pd.Series) -> pd.Series:
    s = s.dropna()
    if len(s) < 36:
        return pd.Series(dtype=float)
    stl = STL(np.log(s), period=12, robust=True).fit()
    sa = np.exp(stl.trend + stl.resid)
    return 100 * ((sa / sa.shift(3)) ** 4 - 1)


def latest_table(idx: pd.DataFrame, india_yoy: pd.Series | None) -> pd.DataFrame:
    y = yoy(idx)
    if india_yoy is not None:  # use MoSPI for India: the official, more detailed series
        y["IND"] = india_yoy.reindex(y.index)
    rows = []
    for c in y.columns:
        s = y[c].dropna()
        if s.empty:
            continue
        name, target, region = COUNTRIES[c]
        mom = momentum(idx[c]) if c != "IND" or india_yoy is None else pd.Series(dtype=float)
        rows.append({
            "iso3": c, "country": name, "region": region, "latest_month": s.index[-1],
            "yoy": s.iloc[-1], "yoy_year_ago": s.iloc[-13] if len(s) > 12 else np.nan,
            "target": target, "gap_to_target": s.iloc[-1] - target,
            "momentum_3m_saar": mom.iloc[-1] if len(mom) else np.nan,
            "peak_yoy": s["2021":].max() if len(s["2021":]) else np.nan,
            "peak_month": s["2021":].idxmax() if len(s["2021":]) else pd.NaT,
            "source": "MoSPI" if (c == "IND" and india_yoy is not None) else "OECD via FRED"})
    return pd.DataFrame(rows).sort_values("gap_to_target", ascending=False).reset_index(drop=True)


def global_pressure(y: pd.DataFrame) -> pd.DataFrame:
    """Monthly: share of countries above target, median gap and spread."""
    gaps = y.sub(pd.Series({c: COUNTRIES[c][1] for c in y.columns}), axis=1)
    n = gaps.notna().sum(axis=1)
    out = pd.DataFrame({
        "countries": n,
        "share_above_target": 100 * (gaps > 0).sum(axis=1) / n,
        "median_gap": gaps.median(axis=1),
        "median_yoy": y.median(axis=1),
        "dispersion": y.std(axis=1),
    })
    return out[n >= max(5, int(0.6 * y.shape[1]))]


def synchronisation(y: pd.DataFrame, window: int = 24) -> pd.Series:
    """Average pairwise correlation of yearly inflation over a rolling window."""
    d = y.dropna(axis=1, thresh=int(0.8 * len(y)))
    vals = {}
    for end in range(window, len(d) + 1):
        w = d.iloc[end - window:end].dropna(axis=1)
        if w.shape[1] < 4:
            continue
        c = w.corr().values
        vals[d.index[end - 1]] = c[np.triu_indices_from(c, 1)].mean()
    return pd.Series(vals, name="sync")


def clusters(y: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Group countries whose inflation paths looked alike (hierarchical clustering)."""
    span = y["IND"].dropna().index if "IND" in y and y["IND"].notna().sum() > 60 else y.dropna(how="all").index
    d = y.loc[span[0]:span[-1]]
    d = d.dropna(axis=1, thresh=int(0.95 * len(d))).dropna()
    X = ((d - d.mean()) / d.std()).T  # each country = one standardised path
    best = (None, -1, None)
    for k in range(2, min(6, len(X) - 1)):
        lab = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
        s = silhouette_score(X, lab)
        if s > best[1]:
            best = (k, s, lab)
    k, s, lab = best
    out = pd.DataFrame({"iso3": X.index, "cluster": lab})
    out["country"] = out.iso3.map(lambda c: COUNTRIES[c][0])
    # name clusters by the timing of their post-2020 peak
    peaks = d["2021":].idxmax()
    order = (out.assign(peak=out.iso3.map(peaks)).groupby("cluster")["peak"].median().sort_values())
    names = {cl: f"Group {i + 1}" for i, cl in enumerate(order.index)}
    out["cluster_name"] = out.cluster.map(names)
    out["peak_month"] = out.iso3.map(peaks)
    out["peak_yoy"] = out.iso3.map(d["2021":].max())
    meta = {"k": int(k), "silhouette": round(float(s), 3), "window": f"{d.index[0]:%b %Y}-{d.index[-1]:%b %Y}"}
    return out.sort_values(["cluster_name", "peak_month"]), meta


def spillovers(y: pd.DataFrame, india_yoy: pd.Series, maxlag: int = 6) -> pd.DataFrame:
    """Does inflation abroad help predict India's (Granger), and how correlated are they?"""
    rows = []
    india = india_yoy.dropna()
    world = y.drop(columns=["IND"], errors="ignore")
    sources = {**{c: world[c] for c in ("USA", "CHN", "GBR", "DEU") if c in world},
               "WORLD": world.median(axis=1)}
    for src, s in sources.items():
        d = pd.concat([india.rename("ind"), s.rename("src")], axis=1).dropna().diff().dropna()
        if len(d) < 48:
            continue
        res = grangercausalitytests(d[["ind", "src"]], maxlag=maxlag)
        p = {lag: r[0]["ssr_ftest"][1] for lag, r in res.items()}
        best = min(p, key=p.get)
        padj = min(1.0, p[best] * len(p))
        lvl = pd.concat([india, s], axis=1).dropna()
        name = "the median of other countries" if src == "WORLD" else COUNTRIES[src][0]
        rows.append({"source": name, "best_lag_months": best, "p_value": round(padj, 4),
                     "correlation_levels": round(float(lvl.corr().iloc[0, 1]), 3), "n": len(d),
                     "reading": (f"Inflation in {name} helps predict India's about {best} month(s) later."
                                 if padj < 0.05 else
                                 f"No reliable evidence that inflation in {name} leads India's.")})
    return pd.DataFrame(rows)


def india_crosscheck(idx: pd.DataFrame, india_yoy: pd.Series) -> dict | None:
    """Compare OECD's India CPI with MoSPI's CPI (Combined)."""
    if "IND" not in idx:
        return None
    o = yoy(idx[["IND"]])["IND"]
    both = pd.concat([o.rename("oecd"), india_yoy.rename("mospi")], axis=1).dropna()
    if len(both) < 12:
        return None
    diff = both.oecd - both.mospi
    return {"months": len(both), "window": f"{both.index[0]:%b %Y}-{both.index[-1]:%b %Y}",
            "correlation": round(float(both.corr().iloc[0, 1]), 3),
            "mean_abs_gap": round(float(diff.abs().mean()), 2),
            "max_abs_gap": round(float(diff.abs().max()), 2),
            "max_gap_month": f"{diff.abs().idxmax():%b %Y}",
            "same_series": bool(diff.abs().mean() < 0.15)}


def _airline(s: pd.Series, h: int) -> np.ndarray:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    r = SARIMAX(np.log(s), order=(0, 1, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
    return np.exp(r.forecast(h).values)


def _hw(s: pd.Series, h: int) -> np.ndarray:
    return ExponentialSmoothing(s, trend="add", damped_trend=True, seasonal="mul",
                                seasonal_periods=12).fit().forecast(h).values


def _naive(s: pd.Series, h: int) -> np.ndarray:
    g = s.iloc[-1] / s.iloc[-13]
    return np.array([s.iloc[-12 + k] * g for k in range(h)])


GLOBAL_MODELS = {"SARIMA": _airline, "Holt-Winters": _hw, "Naive": _naive}


def country_forecasts(idx: pd.DataFrame, h: int = 12, origins: int = 18) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per country: backtest three models, keep the best, forecast 12 months of yearly inflation."""
    fc_rows, sc_rows = [], []
    for c in idx.columns:
        s = idx[c].dropna()
        if len(s) < 60 or c == "IND":
            continue
        errs = {m: [] for m in GLOBAL_MODELS}
        for o in range(len(s) - origins, len(s)):
            tr = s.iloc[:o]
            for m, fn in GLOBAL_MODELS.items():
                try:
                    lv = fn(tr, h)
                except Exception:
                    continue
                for k in range(h):
                    t = o + k
                    if t >= len(s):
                        break
                    pred = 100 * (lv[k] / tr.iloc[-12 + k] - 1)
                    act = 100 * (s.iloc[t] / s.iloc[t - 12] - 1)
                    errs[m].append((k + 1, pred - act))
        maes = {m: np.mean([abs(e) for _, e in v]) for m, v in errs.items() if v}
        best = min(maes, key=maes.get)
        for m, v in maes.items():
            sc_rows.append({"iso3": c, "country": COUNTRIES[c][0], "model": m, "mae": v, "is_best": m == best})
        lv = GLOBAL_MODELS[best](s, h)
        dates = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS")
        e_by_h = pd.DataFrame(errs[best], columns=["h", "e"])
        for k, d in enumerate(dates):
            path = 100 * (lv[k] / s.iloc[-12 + k] - 1)
            e = e_by_h[e_by_h.h == k + 1].e
            lo, hi = np.quantile(e, [0.1, 0.9]) if len(e) >= 5 else (np.nan, np.nan)
            fc_rows.append({"iso3": c, "country": COUNTRIES[c][0], "date": d, "h": k + 1,
                            "forecast_yoy": path, "lower_80": path - hi, "upper_80": path - lo,
                            "model": best})
    return pd.DataFrame(fc_rows), pd.DataFrame(sc_rows)


def run(india_yoy: pd.Series, log=print, folder: Path | None = None) -> dict | None:
    f = find_file(folder)
    if f is None:
        log("No global file in data/global/: skipping the Global tab.")
        return None
    log(f"Global: reading {f.name} ...")
    idx, checks = read_fred(f)
    y = yoy(idx)
    # For analysis, India = MoSPI only (official CPI Combined). OECD's India series is used only
    # in the cross-check, because the two sources are not always the same index.
    y_with_india = y.copy()
    y_with_india["IND"] = india_yoy.reindex(y.index)
    log("Global: comparisons, pressure, synchronisation and clusters ...")
    latest = latest_table(idx, india_yoy)
    pres = global_pressure(y_with_india)
    sync = synchronisation(y_with_india)
    cl, cl_meta = clusters(y_with_india)
    spill = spillovers(y, india_yoy)
    xchk = india_crosscheck(idx, india_yoy)
    if xchk:
        checks.append({"check": "Global: OECD India vs MoSPI India",
                       "status": "pass" if xchk["same_series"] else "warn",
                       "detail": (f"{xchk['window']}: correlation {xchk['correlation']}, mean gap "
                                  f"{xchk['mean_abs_gap']} pts, largest {xchk['max_abs_gap']} pts in "
                                  f"{xchk['max_gap_month']}. ")
                                 + ("Same series." if xchk["same_series"] else
                                    "The two sources differ, so the app uses MoSPI for India.")})
    log("Global: forecasting each country (3 models, 18-month backtest) ...")
    fc, sc = country_forecasts(idx)
    long = y_with_india.stack().rename("yoy").reset_index()
    long.columns = ["date", "iso3", "yoy"]
    long["country"] = long.iso3.map(lambda c: COUNTRIES[c][0])
    return {"checks": checks, "latest": latest, "yoy_long": long, "pressure": pres.reset_index(names="date"),
            "sync": sync.reset_index().rename(columns={"index": "date"}), "clusters": cl,
            "spillovers": spill, "forecasts": fc, "scores": sc,
            "meta": {"file": f.name, "clusters": cl_meta, "india_crosscheck": xchk,
                     "countries": len(idx.columns)}}
