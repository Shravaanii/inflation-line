-- Inflation in one month
SELECT strftime(date, '%b %Y') AS month, round(headline_yoy, 2) AS inflation_pct, round(food_yoy, 2) AS food_pct, repo_rate
FROM headline
WHERE year(date) = {year} AND month(date) = {month}
