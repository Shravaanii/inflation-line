"""Forecast headline CPI inflation 1-12 months ahead and compare models fairly.

All models forecast the index level; yearly inflation is then computed from the forecast
and the known index 12 months earlier. Models are compared with a rolling-origin backtest:
at each of the last N months we pretend we are standing at that month, fit on data up to
that point only, forecast ahead, and score against what actually happened.
"""
from __future__ import annotations

import itertools
import warnings

import numpy as np
import optuna
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from .config import BACKTEST_ORIGINS, FORECAST_HORIZON, OPTUNA_TRIALS, STABILITY_SEEDS

optuna.logging.set_verbosity(optuna.logging.WARNING)
warnings.filterwarnings("ignore")
H = FORECAST_HORIZON


# ---------- models: each takes an index series and returns H future index levels ----------

def naive_yoy(idx: pd.Series, h: int = H, **_) -> np.ndarray:
    """Baseline: yearly inflation stays at its latest value."""
    growth = idx.iloc[-1] / idx.iloc[-13]
    return np.array([idx.iloc[-12 + k] * growth if k < 12 else np.nan for k in range(h)])


def choose_sarima_order(idx: pd.Series) -> tuple:
    """Pick (p,1,q)(P,1,Q,12) by AIC on the training data only."""
    y = np.log(idx)
    best, best_aic = None, np.inf
    for p, q, P, Q in itertools.product([0, 1, 2], [0, 1, 2], [0, 1], [0, 1]):
        try:
            r = SARIMAX(y, order=(p, 1, q), seasonal_order=(P, 1, Q, 12)).fit(disp=False)
        except Exception:
            continue
        if r.aic < best_aic:
            best, best_aic = ((p, 1, q), (P, 1, Q, 12)), r.aic
    return best


def sarima(idx: pd.Series, h: int = H, order=None, **_) -> np.ndarray:
    order = order or ((1, 1, 1), (0, 1, 1, 12))
    r = SARIMAX(np.log(idx), order=order[0], seasonal_order=order[1]).fit(disp=False)
    return np.exp(r.forecast(h).values)


def holt_winters(idx: pd.Series, h: int = H, **_) -> np.ndarray:
    r = ExponentialSmoothing(idx, trend="add", damped_trend=True, seasonal="mul",
                             seasonal_periods=12).fit()
    return r.forecast(h).values


def _features(m: pd.Series) -> pd.DataFrame:
    """Lagged monthly log-changes plus calendar month (cyclic)."""
    X = pd.DataFrame({f"lag{k}": m.shift(k) for k in range(1, 13)}, index=m.index)
    X["yoy_lag1"] = m.rolling(12).sum().shift(1)
    X["month_sin"] = np.sin(2 * np.pi * m.index.month / 12)
    X["month_cos"] = np.cos(2 * np.pi * m.index.month / 12)
    return X


def gbm(idx: pd.Series, h: int = H, params: dict | None = None, seed: int = 0, **_) -> np.ndarray:
    """Gradient boosting on lagged monthly changes, forecast step by step (recursive)."""
    params = params or {"n_estimators": 200, "max_depth": 2, "learning_rate": 0.05, "subsample": 0.8}
    m = 100 * np.log(idx).diff()
    X, y = _features(m), m
    ok = X.notna().all(axis=1) & y.notna()
    model = GradientBoostingRegressor(random_state=seed, **params).fit(X[ok], y[ok])
    hist = m.copy()
    level = idx.iloc[-1]
    out = []
    for k in range(h):
        nxt = hist.index[-1] + pd.offsets.MonthBegin(1)
        hist.loc[nxt] = np.nan
        x = _features(hist).iloc[[-1]]
        step = float(model.predict(x)[0])
        hist.loc[nxt] = step
        level *= np.exp(step / 100)
        out.append(level)
    return np.array(out)


MODELS = {"Naive (inflation stays the same)": naive_yoy, "SARIMA": sarima,
          "Holt-Winters": holt_winters, "Gradient boosting (Optuna)": gbm}


# ---------- evaluation ----------

def yoy_path(idx: pd.Series, fc_levels: np.ndarray) -> np.ndarray:
    """Turn forecast index levels into yearly inflation using the known index a year earlier."""
    base = idx.iloc[-12:].values
    return 100 * (fc_levels[:12] / base[: len(fc_levels[:12])] - 1)


def backtest(idx: pd.Series, model, n_origins: int = BACKTEST_ORIGINS, step: int = 1, **kw) -> pd.DataFrame:
    rows = []
    T = len(idx)
    for o in range(T - n_origins, T, step):
        train = idx.iloc[:o]
        fc = model(train, H, **kw)
        pred_yoy = yoy_path(train, fc)
        for k in range(H):
            t = o + k
            if t >= T:
                break
            actual = 100 * (idx.iloc[t] / idx.iloc[t - 12] - 1)
            rows.append({"origin": idx.index[o - 1], "target": idx.index[t], "h": k + 1,
                         "forecast": pred_yoy[k], "actual": actual, "error": pred_yoy[k] - actual})
    return pd.DataFrame(rows)


def score(bt: pd.DataFrame) -> dict:
    by_h = bt.groupby("h")["error"].apply(lambda e: e.abs().mean())
    return {"mae_all": float(bt["error"].abs().mean()),
            "rmse_all": float(np.sqrt((bt["error"] ** 2).mean())),
            **{f"mae_h{h}": float(by_h.get(h, np.nan)) for h in (1, 3, 6, 12)}}


# ---------- Optuna tuning for the ML model ----------

def tune_gbm(idx_train: pd.Series, seed: int, n_trials: int = OPTUNA_TRIALS) -> dict:
    """Tune on data before the backtest window only (no peeking), with its own mini-backtest."""
    def objective(trial):
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 50, 400, step=50),
            "max_depth": trial.suggest_int("max_depth", 1, 4),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 2, 12),
        }
        # every 3rd of the last 18 months as origins keeps tuning fast
        bt = backtest(idx_train, gbm, n_origins=18, step=3, params=params, seed=seed)
        return bt["error"].abs().mean()

    study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return {**study.best_params, "_tuning_mae": study.best_value}


def run(idx: pd.Series, log=print) -> dict:
    idx = idx.dropna()
    cut = len(idx) - BACKTEST_ORIGINS
    pre = idx.iloc[:cut]

    log(f"Choosing SARIMA order on {pre.index[0]:%b %Y}-{pre.index[-1]:%b %Y} ...")
    order = choose_sarima_order(pre)

    log(f"Tuning gradient boosting with Optuna ({len(STABILITY_SEEDS)} seeds x {OPTUNA_TRIALS} trials) ...")
    stab_rows, seed_params = [], {}
    for s in STABILITY_SEEDS:
        p = tune_gbm(pre, seed=s)
        tuning_mae = p.pop("_tuning_mae")
        seed_params[s] = p
        bt = backtest(idx, gbm, params=p, seed=s)
        stab_rows.append({"seed": s, "tuning_mae": tuning_mae, **score(bt), **p})
    stability = pd.DataFrame(stab_rows)
    # Use the seed whose backtest MAE is the median: a typical run, not a lucky one.
    med_seed = int(stability.sort_values("mae_all").iloc[len(stability) // 2]["seed"])
    gbm_params = seed_params[med_seed]

    log("Backtesting all models ...")
    kwargs = {"SARIMA": {"order": order},
              "Gradient boosting (Optuna)": {"params": gbm_params, "seed": med_seed}}
    bts, scores = {}, []
    for name, fn in MODELS.items():
        bt = backtest(idx, fn, **kwargs.get(name, {}))
        bt["model"] = name
        bts[name] = bt
        scores.append({"model": name, **score(bt)})
    scores = pd.DataFrame(scores).sort_values("mae_all").reset_index(drop=True)
    best = scores.iloc[0]["model"]

    log(f"Best model in backtest: {best}. Forecasting the next {H} months ...")
    future_dates = pd.date_range(idx.index[-1] + pd.offsets.MonthBegin(1), periods=H, freq="MS")
    fc_rows = []
    for name, fn in MODELS.items():
        lv = fn(idx, H, **kwargs.get(name, {}))
        path = yoy_path(idx, lv)
        err = bts[name]
        for k, d in enumerate(future_dates):
            e = err[err.h == k + 1]["error"]
            lo, hi = (np.quantile(e, [0.1, 0.9]) if len(e) >= 5 else (np.nan, np.nan))
            # interval = forecast minus the error quantiles (error = forecast - actual)
            fc_rows.append({"model": name, "date": d, "h": k + 1, "forecast_yoy": path[k],
                            "lower_80": path[k] - hi, "upper_80": path[k] - lo,
                            "is_best": name == best})
    forecasts = pd.DataFrame(fc_rows)

    meta = {"sarima_order": str(order), "best_model": best, "gbm_params": gbm_params,
            "gbm_seed_used": med_seed, "train_end": f"{idx.index[-1]:%b %Y}",
            "backtest_window": f"{idx.index[cut]:%b %Y}-{idx.index[-1]:%b %Y}",
            "tuning_window": f"{pre.index[0]:%b %Y}-{pre.index[-1]:%b %Y}"}
    return {"scores": scores, "backtests": pd.concat(bts.values(), ignore_index=True),
            "forecasts": forecasts, "stability": stability, "meta": meta}
