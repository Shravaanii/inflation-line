-- The last three months, with the repo rate in force today
SELECT strftime(date, '%b %Y') AS month,
       round(headline_yoy, 2)   AS inflation_pct,
       round(food_yoy, 2)       AS food_pct,
       (SELECT repo_rate FROM repo_decisions ORDER BY date DESC LIMIT 1)        AS repo_now,
       (SELECT strftime(max(date), '%d %b %Y') FROM repo_decisions)              AS repo_since
FROM headline
ORDER BY date DESC
LIMIT 3
