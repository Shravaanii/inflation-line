-- The biggest risers and fallers in the latest month
SELECT item, side, round(yoy, 1) AS inflation_pct
FROM top_items_2026
WHERE date = (SELECT max(date) FROM top_items_2026)
ORDER BY yoy DESC
