-- The three divisions with the highest inflation in the latest month
SELECT division, yoy
FROM divisions_2026
WHERE date = (SELECT max(date) FROM divisions_2026)
ORDER BY yoy DESC
LIMIT 3
