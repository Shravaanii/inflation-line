-- Every month an item appeared in the 2026 top-five lists
SELECT strftime(date, '%b %Y') AS month, item, side, round(yoy, 1) AS inflation_pct
FROM top_items_2026
WHERE item ILIKE '%{item}%'
ORDER BY date
