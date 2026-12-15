-- How far off each forecasting model was in the backtest, in percentage points
SELECT model, round(mae_all, 2) AS avg_error_pts, round(mae_h1, 2) AS one_month, round(mae_h12, 2) AS twelve_months
FROM forecast_scores
ORDER BY mae_all
