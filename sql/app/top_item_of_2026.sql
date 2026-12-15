-- The item that topped the monthly lists most often in 2026
SELECT strftime(date, '%Y') AS y, item, round(avg(yoy), 1) AS v, count(*) AS n
FROM top_items_2026
WHERE side = 'high'
GROUP BY 1, 2
ORDER BY n DESC, v DESC
LIMIT 1
