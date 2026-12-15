-- Latest 13 months of official inflation (this month and a year earlier)
SELECT date, headline_yoy, food_yoy, nonfood_yoy, momentum_3m_saar, repo_rate, series
FROM headline
WHERE headline_yoy IS NOT NULL
ORDER BY date DESC
LIMIT 13
