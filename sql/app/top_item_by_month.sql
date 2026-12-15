-- 2026: the item with the highest yearly inflation in each month
SELECT date, item, yoy
FROM top_items_2026
WHERE side = 'high' AND rank = 1
