# Findings

Data: MoSPI All India CPI (Base 2012=100), up to November 2026. Generated automatically by `run_pipeline.py`.

## Summary

- In November 2026, retail inflation was 6.17%, above the RBI's 6% upper limit (a year earlier it was 0.71%).
- It is mainly driven by food prices: food inflation is 9.04% and the rest of the basket 4.72%, with Onion, Garlic rising fastest.
- The SARIMA model expects about 4.8% by November 2027, likely between 0.97% and 6.08%.

## Data quality checks

| Check | Result | Detail |
|---|---|---|
| Month names are valid | pass | 0 invalid month labels |
| No duplicate month-series rows | pass | 0 duplicate rows found and removed (kept the newest file) |
| Housing Combined = Housing Urban | pass | max gap where both exist: 0.0; filled 10 blank Combined values from Urban |
| No missing index values | pass | 0 missing (rural Housing is not published by MoSPI and is excluded) |
| No missing months | pass | 133 months from Jan 2013 to Jan 2024; 0 series with gaps |
| Index values are positive | pass | range 85.3 to 295.3 |
| General index = weighted sum of groups | pass | mean gap 0.04, max gap 0.10 index points (rounding to 1 decimal explains small gaps) |
| Provisional or imputed values flagged | pass | status counts {'F': 3668, 'P': 28, 'F*': 27, 'F+': 1}; imputed months: Apr 2020, May 2020 |

## Statistical tests

| Test | Series | p-value | What it means |
|---|---|---|---|
| ADF unit-root test | headline_yoy | 0.338 | Cannot reject a unit root. Combined with KPSS: unclear (the two tests disagree). |
| KPSS stationarity test | headline_yoy | 0.1 | Cannot reject stationarity (p is capped at 0.01-0.10 by the test table). |
| ADF unit-root test | headline_mom | 0.0 | Rejects a unit root. Combined with KPSS: stationary (both tests agree). |
| KPSS stationarity test | headline_mom | 0.1 | Cannot reject stationarity (p is capped at 0.01-0.10 by the test table). |
| Shapiro-Wilk normality | headline_mom | 0.1141 | No evidence against normality. |
| Normal vs Student-t fit (AIC) | headline_mom |  | Student-t (fat tails) fits better; large price jumps are more common than a bell curve predicts. |
| Kruskal-Wallis (seasonality by month) | headline_mom | 0.0 | Price changes differ by calendar month (seasonal). Typically highest in July (0.94%) and lowest in December (-0.45%). |
| Mann-Whitney U (before vs from 2020) | headline_yoy | 0.0 | Median inflation was 4.51% before 2020 and 6.07% from 2020; the difference is statistically significant. |
| Granger causality (food_yoy -> core_yoy) | core_yoy | 0.7074 | No reliable evidence that food inflation leads core inflation. |
| Granger causality (fuel_yoy -> core_yoy) | core_yoy | 1.0 | No reliable evidence that fuel inflation leads core inflation. |
| OLS pass-through (HAC errors) | core_yoy | 0.0037 | Core inflation is mostly explained by its own past (coefficient 0.85). A 1 point rise in fuel inflation adds 0.027 points to core next month (significant, long-run about 0.18); food adds 0.006 (not significant, long-run about 0.04). |

## Forecast accuracy (rolling backtest)

Backtest window Dec 2024-Nov 2026; Optuna tuned on Jan 2013-Nov 2024 only.

| Model | MAE all (pts) | MAE 1 month | MAE 6 months | MAE 12 months |
|---|---|---|---|---|
| SARIMA | 1.14 | 0.35 | 1.22 | 1.74 |
| Holt-Winters | 1.17 | 0.33 | 1.31 | 1.77 |
| Gradient boosting (Optuna) | 1.21 | 0.27 | 1.25 | 1.91 |
| Naive (inflation stays the same) | 1.89 | 0.50 | 2.18 | 2.62 |

Best model: **SARIMA**, 40% lower error than the naive baseline.

## Stability across Optuna runs

Gradient boosting was tuned 5 times with different random seeds. Backtest MAE ranged 1.11 to 1.31 points (mean 1.21, std 0.070). The median run's settings are used.

## Inflation Pressure Index

Equal-weight index vs principal-component weights: correlation 0.992 (first component explains 59% of the variation). PCA weights: gap_to_target 0.308, core_yoy 0.24, momentum_3m_saar 0.152, breadth_above_6 0.299.

## Recent unusual price moves

| Month | Subgroup | Month-on-month % | Usual for that month % | Robust z |
|---|---|---|---|---|
| Sep 2023 | Vegetables | -15.72 | -1.52 | -3.6 |
| Sep 2023 | Housing | -0.11 | 0.47 | -4.16 |
| Sep 2023 | Fuel and light | -3.86 | 0.4 | -9.3 |
| Aug 2023 | Spices | 3.16 | 0.56 | 4.77 |
| Jul 2023 | Vegetables | 38.16 | 8.49 | 7.53 |
| Jul 2023 | Spices | 3.63 | 0.78 | 5.22 |
| Jun 2023 | Oils and fats | -3.29 | 0.16 | -6.37 |
| May 2023 | Oils and fats | -2.8 | 0.17 | -5.48 |
| Apr 2023 | Oils and fats | -2.4 | 0.25 | -4.88 |
| Mar 2023 | Oils and fats | -2.61 | 0.0 | -4.81 |

## Global comparison

Not run: no FRED file in data/global/.

## Limitations

- Core inflation is computed by removing the food & beverages and fuel & light groups using MoSPI's published weights; RBI and other analysts may use slightly different definitions.
- April-May 2020 values were imputed by MoSPI during the lockdown (flagged F* / F+).
- The 2012-base series ends in December 2025. MoSPI's new 2024-base series uses a different basket, so forecasts made here are not directly comparable to 2026 releases.
- Forecasts use only past CPI values: no rainfall, oil price, exchange rate or policy-rate data. Shocks such as a failed monsoon are not anticipated.
- The regression's residuals are autocorrelated (see Ljung-Box), so Newey-West (HAC) standard errors are used; coefficients describe association, not proven cause.

## Facts used by the explanation

```json
{
  "latest_month": "November 2026",
  "cpi_series": "base 2024=100 (new series from January 2026)",
  "headline_inflation_pct": 6.17,
  "headline_a_year_earlier_pct": 0.71,
  "food_inflation_pct": 9.04,
  "nonfood_inflation_pct": 4.72,
  "momentum_3m_annualised_pct": 3.22,
  "repo_rate_pct": 5.5,
  "rbi_target_pct": 4.0,
  "rbi_upper_band_pct": 6.0,
  "pressure_index": 0.48,
  "pressure_regime": "Normal",
  "fastest_rising_divisions": {
    "Restaurants and accommodation services": 10.73,
    "Food and beverages": 8.64,
    "Personal care, social protection and miscellaneous": 6.87
  },
  "fastest_rising_items": {
    "Onion": 117.87,
    "Garlic": 65.84,
    "Lemon": 42.48
  },
  "best_forecast_model": "SARIMA",
  "best_model_backtest_mae_pts": 1.14,
  "forecast_in_6_months_pct": 5.27,
  "forecast_in_12_months_pct": 4.8,
  "forecast_12m_range_80pct": [
    0.97,
    6.08
  ],
  "forecast_12m_month": "November 2027"
}
```
