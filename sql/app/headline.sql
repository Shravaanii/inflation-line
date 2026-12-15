-- Official headline and food inflation, Jan 2014 to the latest month
SELECT *
FROM headline
WHERE headline_yoy IS NOT NULL
ORDER BY date
