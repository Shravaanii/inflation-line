"""Statistical tests with SciPy and Statsmodels.

Every test returns a row with a plain-English reading so the app and report can show it
without the reader needing to interpret p-values.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import adfuller, grangercausalitytests, kpss

ALPHA = 0.05
MIN_N = 36  # below this, results are flagged as small-sample


def _row(test, series, stat, p, reading, n, extra=""):
    return {"test": test, "series": series, "statistic": round(float(stat), 4),
            "p_value": round(float(p), 4), "n": int(n),
            "small_sample": bool(n < MIN_N), "reading": reading, "detail": extra}


def stationarity(s: pd.Series, name: str) -> list[dict]:
    s = s.dropna()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        adf_stat, adf_p, *_ = adfuller(s, autolag="AIC")
        kpss_stat, kpss_p, *_ = kpss(s, regression="c", nlags="auto")
    adf_ok, kpss_ok = adf_p < ALPHA, kpss_p >= ALPHA
    verdict = ("stationary (both tests agree)" if adf_ok and kpss_ok else
               "not stationary (both tests agree)" if not adf_ok and not kpss_ok else
               "unclear (the two tests disagree)")
    return [
        _row("ADF unit-root test", name, adf_stat, adf_p,
             f"{'Rejects' if adf_ok else 'Cannot reject'} a unit root. Combined with KPSS: {verdict}.", len(s)),
        _row("KPSS stationarity test", name, kpss_stat, kpss_p,
             f"{'Cannot reject' if kpss_ok else 'Rejects'} stationarity (p is capped at 0.01-0.10 by the test table).",
             len(s)),
    ]


def distribution(mom: pd.Series, name: str) -> list[dict]:
    """Are monthly price changes normally distributed, or fat-tailed?"""
    x = mom.dropna().values
    sw_stat, sw_p = stats.shapiro(x)
    df_t, loc_t, sc_t = stats.t.fit(x)
    ll_t = stats.t.logpdf(x, df_t, loc_t, sc_t).sum()
    ll_n = stats.norm.logpdf(x, x.mean(), x.std(ddof=0)).sum()
    aic_t, aic_n = 2 * 3 - 2 * ll_t, 2 * 2 - 2 * ll_n
    better = "Student-t (fat tails)" if aic_t < aic_n else "Normal"
    return [
        _row("Shapiro-Wilk normality", name, sw_stat, sw_p,
             "Monthly changes are NOT normally distributed." if sw_p < ALPHA
             else "No evidence against normality.", len(x),
             f"skewness {stats.skew(x):.2f}, excess kurtosis {stats.kurtosis(x):.2f}"),
        _row("Normal vs Student-t fit (AIC)", name, aic_n - aic_t, np.nan,
             f"{better} fits better; large price jumps are more common than a bell curve predicts."
             if better.startswith("Student") else f"{better} fits better.", len(x),
             f"t degrees of freedom {df_t:.1f}; AIC normal {aic_n:.1f}, AIC t {aic_t:.1f}"),
    ]


def regime_change(yoy: pd.Series, name: str, split: str = "2020-01-01") -> list[dict]:
    a, b = yoy[:split].dropna().iloc[:-1], yoy[split:].dropna()
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return [_row("Mann-Whitney U (before vs from 2020)", name, u, p,
                 f"Median inflation was {a.median():.2f}% before 2020 and {b.median():.2f}% from 2020; "
                 + ("the difference is statistically significant." if p < ALPHA
                    else "the difference is not statistically significant."),
                 len(a) + len(b), f"n before {len(a)}, n after {len(b)}")]


def seasonality(mom: pd.Series, name: str) -> list[dict]:
    s = mom.dropna()
    groups = [g.values for _, g in s.groupby(s.index.month)]
    h, p = stats.kruskal(*groups)
    by_m = s.groupby(s.index.month).median()
    hi, lo = by_m.idxmax(), by_m.idxmin()
    mname = lambda m: pd.Timestamp(2000, m, 1).strftime("%B")
    return [_row("Kruskal-Wallis (seasonality by month)", name, h, p,
                 ("Price changes differ by calendar month (seasonal). " if p < ALPHA else
                  "No significant seasonal pattern. ")
                 + f"Typically highest in {mname(hi)} ({by_m[hi]:.2f}%) and lowest in {mname(lo)} ({by_m[lo]:.2f}%).",
                 len(s))]


def granger(ind: pd.DataFrame, cause: str, effect: str, maxlag: int = 6) -> list[dict]:
    """Does past `cause` help predict `effect` beyond effect's own past?

    Tested on month-on-month differences of the yearly rates, which are closer to stationary.
    """
    d = ind[[effect, cause]].dropna().diff().dropna()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = grangercausalitytests(d, maxlag=maxlag)
    pvals = {lag: r[0]["ssr_ftest"][1] for lag, r in res.items()}
    best = min(pvals, key=pvals.get)
    p = pvals[best] * len(pvals)  # Bonferroni correction for testing several lags
    p = min(p, 1.0)
    reading = (f"Past {cause.replace('_yoy','')} inflation helps predict {effect.replace('_yoy','')} inflation "
               f"(strongest at {best} month lag)." if p < ALPHA else
               f"No reliable evidence that {cause.replace('_yoy','')} inflation leads "
               f"{effect.replace('_yoy','')} inflation.")
    return [_row(f"Granger causality ({cause} -> {effect})", effect, res[best][0]["ssr_ftest"][0], p,
                 reading, len(d), "p-value Bonferroni-corrected across lags 1-" + str(maxlag))]


def passthrough_regression(ind: pd.DataFrame) -> tuple[list[dict], pd.DataFrame]:
    """Econometric model: how much do food and fuel shocks pass into core inflation?

    core_t = a + b1*core_(t-1) + b2*food_(t-1) + b3*fuel_(t-1) + e, Newey-West (HAC) errors.
    """
    d = pd.DataFrame({
        "core": ind["core_yoy"],
        "core_lag1": ind["core_yoy"].shift(1),
        "food_lag1": ind["food_yoy"].shift(1),
        "fuel_lag1": ind["fuel_yoy"].shift(1),
    }).dropna()
    X = sm.add_constant(d[["core_lag1", "food_lag1", "fuel_lag1"]])
    model = sm.OLS(d["core"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 6})
    coefs = pd.DataFrame({"coef": model.params, "std_err": model.bse, "p_value": model.pvalues}).round(4)
    lb = acorr_ljungbox(model.resid, lags=[12], return_df=True)
    b_food, b_fuel, b_core = (model.params[k] for k in ("food_lag1", "fuel_lag1", "core_lag1"))
    p_food, p_fuel = model.pvalues["food_lag1"], model.pvalues["fuel_lag1"]
    lr = lambda b: b / (1 - b_core) if b_core < 1 else np.nan
    sig = lambda p: "significant" if p < ALPHA else "not significant"
    reading = (f"Core inflation is mostly explained by its own past (coefficient {b_core:.2f}). "
               f"A 1 point rise in fuel inflation adds {b_fuel:.3f} points to core next month "
               f"({sig(p_fuel)}, long-run about {lr(b_fuel):.2f}); food adds {b_food:.3f} "
               f"({sig(p_food)}, long-run about {lr(b_food):.2f}).")
    rows = [_row("OLS pass-through (HAC errors)", "core_yoy", model.rsquared, min(p_food, p_fuel),
                 reading, len(d), f"R-squared {model.rsquared:.3f}; Ljung-Box p (12 lags) on residuals "
                                  f"{lb['lb_pvalue'].iloc[0]:.3f}; p shown is the smaller of food/fuel")]
    return rows, coefs


def run_all(ind: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    mom = 100 * ind["headline_index"].pct_change(fill_method=None)
    rows = []
    rows += stationarity(ind["headline_yoy"], "headline_yoy")
    rows += stationarity(100 * np.log(ind["headline_index"]).diff(), "headline_mom")
    rows += distribution(mom, "headline_mom")
    rows += seasonality(mom, "headline_mom")
    rows += regime_change(ind["headline_yoy"], "headline_yoy")
    rows += granger(ind, "food_yoy", "core_yoy")
    rows += granger(ind, "fuel_yoy", "core_yoy")
    reg_rows, coefs = passthrough_regression(ind)
    rows += reg_rows
    return pd.DataFrame(rows), coefs.reset_index(names="term")
