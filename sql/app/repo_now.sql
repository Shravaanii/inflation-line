-- The repo rate in force today (the latest decision)
SELECT repo_rate
FROM repo_decisions
ORDER BY date DESC
LIMIT 1
