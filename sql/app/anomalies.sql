-- Months when a subgroup moved far more than usual for that time of year (2013 to Jan 2024)
SELECT date, series_name, mom_change, usual_for_month, robust_z
FROM anomalies
ORDER BY date
