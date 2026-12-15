-- The best model's forecast for the next 12 months, with its 80% range
SELECT date, forecast_yoy, lower_80, upper_80
FROM forecasts
WHERE is_best
ORDER BY h
