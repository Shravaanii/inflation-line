-- Average, food and highest month for the chosen years
SELECT year, avg_inflation, avg_food, highest_month
FROM yearly_inflation
WHERE year IN ({years})
ORDER BY year
