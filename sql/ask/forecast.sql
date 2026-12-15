-- The best model's forecast for the next 12 months
SELECT strftime(date, '%b %Y') AS month,
       round(forecast_yoy, 2)   AS forecast_pct,
       round(lower_80, 2)       AS low_80,
       round(upper_80, 2)       AS high_80
FROM forecasts
WHERE is_best
ORDER BY h
