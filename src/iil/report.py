"""Static charts (Matplotlib + Seaborn) and a written findings report."""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .config import FIG_DIR, OUT_DIR, RBI_LOWER, RBI_TARGET, RBI_UPPER

INK, MUTED, GRID = "#1f2328", "#6b7280", "#e5e7eb"
C_HEAD, C_CORE, C_FOOD, C_FC = "#2563eb", "#7c3aed", "#d97706", "#059669"


def _style():
    sns.set_theme(style="whitegrid", rc={"grid.color": GRID, "axes.edgecolor": GRID,
                                         "axes.labelcolor": MUTED, "xtick.color": MUTED,
                                         "ytick.color": MUTED, "font.size": 10})


def _band(ax):
    ax.axhspan(RBI_LOWER, RBI_UPPER, color="#10b981", alpha=0.07, lw=0)
    ax.axhline(RBI_TARGET, color="#10b981", lw=1, ls="--")
    ax.text(0.005, RBI_TARGET + 0.15, "RBI target 4%", transform=ax.get_yaxis_transform(),
            color="#047857", fontsize=8)


def make_figures(ind: pd.DataFrame, pressure: pd.DataFrame, sub_yoy: pd.DataFrame,
                 fc: dict) -> list[str]:
    _style()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    files = []

    # 1. Headline, core and food inflation
    d = ind.dropna(subset=["headline_yoy"])
    fig, ax = plt.subplots(figsize=(10, 4.2))
    _band(ax)
    ax.plot(d.index, d.food_yoy, color=C_FOOD, lw=1.2, alpha=0.8, label="Food (CFPI)")
    ax.plot(d.index, d.core_yoy, color=C_CORE, lw=1.6, label="Core (excl. food & fuel)")
    ax.plot(d.index, d.headline_yoy, color=C_HEAD, lw=2.2, label="Headline CPI")
    ax.set_ylabel("Year-on-year, %")
    ax.set_title("India retail inflation: headline, core and food", loc="left", color=INK, fontsize=12)
    ax.legend(frameon=False, ncol=3, loc="upper right")
    fig.tight_layout(); f = FIG_DIR / "01_headline_core_food.png"; fig.savefig(f, dpi=150); plt.close(fig)
    files.append(f.name)

    # 2. Pressure index
    fig, ax = plt.subplots(figsize=(10, 3.4))
    p = pressure["pressure_index"]
    ax.fill_between(p.index, 0, p, where=p > 0, color="#dc2626", alpha=0.25, lw=0)
    ax.fill_between(p.index, 0, p, where=p <= 0, color="#2563eb", alpha=0.20, lw=0)
    ax.plot(p.index, p, color=INK, lw=1.5)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_ylabel("Standard deviations")
    ax.set_title("Inflation Pressure Index (above 0 = hotter than usual)", loc="left", color=INK, fontsize=12)
    fig.tight_layout(); f = FIG_DIR / "02_pressure_index.png"; fig.savefig(f, dpi=150); plt.close(fig)
    files.append(f.name)

    # 3. Heatmap of subgroup inflation, last 24 months
    h = sub_yoy.pivot(index="series_name", columns="date", values="yoy").iloc[:, -24:]
    h = h.loc[h.iloc[:, -1].sort_values(ascending=False).index]
    h.columns = [c.strftime("%b %y") for c in h.columns]
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.heatmap(h, cmap="RdBu_r", center=RBI_TARGET, vmin=-10, vmax=18, linewidths=0.5,
                linecolor="white", cbar_kws={"label": "Year-on-year, %"}, ax=ax)
    ax.set_xlabel(""); ax.set_ylabel("")
    ax.set_title("Where inflation is coming from: subgroups, last 24 months", loc="left", color=INK, fontsize=12)
    fig.tight_layout(); f = FIG_DIR / "03_subgroup_heatmap.png"; fig.savefig(f, dpi=150); plt.close(fig)
    files.append(f.name)

    # 4. Forecast
    best = fc["meta"]["best_model"]
    fb = fc["forecasts"][fc["forecasts"].model == best]
    hist = ind["headline_yoy"].dropna().iloc[-36:]
    fig, ax = plt.subplots(figsize=(10, 4))
    _band(ax)
    ax.plot(hist.index, hist, color=C_HEAD, lw=2.2, label="Actual headline")
    ax.fill_between(fb.date, fb.lower_80, fb.upper_80, color=C_FC, alpha=0.18, lw=0, label="80% range")
    ax.plot(fb.date, fb.forecast_yoy, color=C_FC, lw=2.2, ls="--", label=f"Forecast ({best})")
    ax.set_ylabel("Year-on-year, %")
    ax.set_title("Headline inflation forecast, next 12 months", loc="left", color=INK, fontsize=12)
    ax.legend(frameon=False, loc="upper left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
    fig.tight_layout(); f = FIG_DIR / "04_forecast.png"; fig.savefig(f, dpi=150); plt.close(fig)
    files.append(f.name)

    # 5. Backtest error by horizon
    bt = fc["backtests"].copy()
    bt["abs_error"] = bt["error"].abs()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    sns.lineplot(data=bt, x="h", y="abs_error", hue="model", estimator="mean", errorbar=None,
                 marker="o", ax=ax)
    ax.set_xlabel("Months ahead"); ax.set_ylabel("Mean absolute error, % points")
    ax.set_title("Forecast accuracy by horizon (rolling backtest)", loc="left", color=INK, fontsize=12)
    ax.legend(frameon=False, title=None)
    fig.tight_layout(); f = FIG_DIR / "05_backtest_by_horizon.png"; fig.savefig(f, dpi=150); plt.close(fig)
    files.append(f.name)
    return files


def _global_lines(g: dict | None) -> list[str]:
    if not g:
        return ["## Global comparison", "", "Not run: no FRED file in data/global/.", ""]
    lt, cl, sp, m = g["latest"], g["clusters"], g["spillovers"], g["meta"]
    best = g["scores"][g["scores"].is_best]
    lines = ["## Global comparison", "",
             f"{len(lt)} economies; India from MoSPI, others OECD CPI via FRED ({m['file']}).", "",
             "| Country | Latest month | Inflation % | Target % | Gap (pts) | 3m momentum % |", "|---|---|---|---|---|---|",
             *[f"| {r.country} | {r.latest_month:%b %Y} | {r.yoy:.2f} | {r.target} | {r.gap_to_target:+.2f} | "
               f"{'' if pd.isna(r.momentum_3m_saar) else f'{r.momentum_3m_saar:.2f}'} |" for r in lt.itertuples()], "",
             f"**Clusters** (Ward, k={m['clusters']['k']}, silhouette {m['clusters']['silhouette']}, "
             f"{m['clusters']['window']}):", ""]
    for name, grp in cl.groupby("cluster_name"):
        lines.append(f"- {name}: " + ", ".join(f"{r.country} (peak {r.peak_yoy:.1f}% {r.peak_month:%b %Y})"
                                               for r in grp.itertuples()))
    lines += ["", "**Spillovers to India** (Granger, Bonferroni-corrected):", "",
              *[f"- {r.reading} (p = {r.p_value}, correlation {r.correlation_levels})" for r in sp.itertuples()], "",
              "**Best forecast model per country** (18-origin backtest): "
              + ", ".join(f"{r.country} {r.model} ({r.mae:.2f})" for r in best.itertuples()), ""]
    xc = m.get("india_crosscheck")
    if xc:
        lines += [f"**Source check:** OECD India vs MoSPI, {xc['window']}: correlation {xc['correlation']}, "
                  f"mean gap {xc['mean_abs_gap']} pts.", ""]
    return lines


def write_findings(facts: dict, explanation: str, checks: pd.DataFrame, tests: pd.DataFrame,
                   fc: dict, pressure_attrs: dict, anomalies: pd.DataFrame, glob: dict | None = None) -> None:
    sc = fc["scores"]
    st = fc["stability"]
    naive = sc[sc.model.str.startswith("Naive")].iloc[0]["mae_all"]
    best = sc.iloc[0]
    lines = [
        "# Findings", "",
        f"Data: MoSPI All India CPI (Base 2012=100), up to {facts['latest_month']}. "
        "Generated automatically by `run_pipeline.py`.", "",
        "## Summary", "", explanation, "",
        "## Data quality checks", "",
        "| Check | Result | Detail |", "|---|---|---|",
        *[f"| {r.check} | {r.status} | {r.detail} |" for r in checks.itertuples()], "",
        "## Statistical tests", "",
        "| Test | Series | p-value | What it means |", "|---|---|---|---|",
        *[f"| {r.test} | {r.series} | {'' if pd.isna(r.p_value) else r.p_value} | {r.reading} |"
          for r in tests.itertuples()], "",
        "## Forecast accuracy (rolling backtest)", "",
        f"Backtest window {fc['meta']['backtest_window']}; Optuna tuned on {fc['meta']['tuning_window']} only.", "",
        "| Model | MAE all (pts) | MAE 1 month | MAE 6 months | MAE 12 months |", "|---|---|---|---|---|",
        *[f"| {r.model} | {r.mae_all:.2f} | {r.mae_h1:.2f} | {r.mae_h6:.2f} | {r.mae_h12:.2f} |"
          for r in sc.itertuples()], "",
        f"Best model: **{best.model}**, {100 * (1 - best.mae_all / naive):.0f}% lower error than the naive baseline.", "",
        "## Stability across Optuna runs", "",
        f"Gradient boosting was tuned 5 times with different random seeds. Backtest MAE ranged "
        f"{st.mae_all.min():.2f} to {st.mae_all.max():.2f} points (mean {st.mae_all.mean():.2f}, "
        f"std {st.mae_all.std():.3f}). The median run's settings are used.", "",
        "## Inflation Pressure Index", "",
        f"Equal-weight index vs principal-component weights: correlation "
        f"{pressure_attrs['equal_vs_pca_corr']:.3f} (first component explains "
        f"{100 * pressure_attrs['pca_share']:.0f}% of the variation). PCA weights: "
        + ", ".join(f"{k} {v}" for k, v in pressure_attrs["pca_weights"].items()) + ".", "",
        "## Recent unusual price moves", "",
        "| Month | Subgroup | Month-on-month % | Usual for that month % | Robust z |", "|---|---|---|---|---|",
        *[f"| {r.date:%b %Y} | {r.series_name} | {r.mom_change} | {r.usual_for_month} | {r.robust_z} |"
          for r in anomalies.head(10).itertuples()], "",
        *_global_lines(glob),
        "## Limitations", "",
        "- Core inflation is computed by removing the food & beverages and fuel & light groups using "
        "MoSPI's published weights; RBI and other analysts may use slightly different definitions.",
        "- April-May 2020 values were imputed by MoSPI during the lockdown (flagged F* / F+).",
        "- The 2012-base series ends in December 2025. MoSPI's new 2024-base series uses a different "
        "basket, so forecasts made here are not directly comparable to 2026 releases.",
        "- Forecasts use only past CPI values: no rainfall, oil price, exchange rate or policy-rate data. "
        "Shocks such as a failed monsoon are not anticipated.",
        "- The regression's residuals are autocorrelated (see Ljung-Box), so Newey-West (HAC) standard "
        "errors are used; coefficients describe association, not proven cause.",
        "", "## Facts used by the explanation", "", "```json", json.dumps(facts, indent=2), "```", "",
    ]
    (OUT_DIR / "FINDINGS.md").write_text("\n".join(lines), encoding="utf-8")
