-- Months when inflation was above the RBI's 6% upper limit
SELECT strftime(date, '%b %Y') AS month, round(headline_yoy, 2) AS inflation_pct
FROM headline
WHERE headline_yoy > 6
ORDER BY date DESC
