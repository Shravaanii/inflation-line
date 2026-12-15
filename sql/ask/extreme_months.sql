-- Highest or lowest months since 2014 ({col} and {order} are chosen in code)
SELECT strftime(date, '%b %Y') AS month, round({col}, 2) AS inflation_pct
FROM headline
ORDER BY {col} {order}
LIMIT 5
