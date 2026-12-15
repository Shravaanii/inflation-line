-- Average core inflation (excluding food and fuel) by year, old series
SELECT strftime(date, '%Y') AS y, avg(core_yoy) AS c, count(*) AS n
FROM indicators
WHERE core_yoy IS NOT NULL
GROUP BY 1
