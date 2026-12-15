-- Default answer: headline and food inflation, last 12 months
SELECT strftime(date, '%b %Y') AS month, round(headline_yoy, 2) AS headline, round(food_yoy, 2) AS food
FROM headline
ORDER BY date DESC
LIMIT 12
