SELECT strftime(date, '%b %Y') AS month, round(pressure_index, 2) AS pressure_index, regime
FROM pressure
ORDER BY date DESC
LIMIT 24
