-- The five fastest-rising and five fastest-falling items, each month of 2026
SELECT date, side, rank, item, yoy
FROM top_items_2026
ORDER BY date, side, rank
