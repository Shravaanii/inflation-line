-- The three fastest-rising items in the latest month
SELECT item, yoy
FROM top_items_2026
WHERE side = 'high' AND date = (SELECT max(date) FROM top_items_2026)
ORDER BY rank
LIMIT 3
