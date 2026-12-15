-- Backtest error of every forecasting model, best first
SELECT *
FROM forecast_scores
ORDER BY mae_all
