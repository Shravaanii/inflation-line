-- For each full year of the old series: the subgroup with the highest average inflation
WITH yearly AS (
    SELECT strftime(date, '%Y') AS y, series_name, avg(yoy) AS v, count(*) AS n
    FROM subgroup_yoy
    GROUP BY 1, 2
),
ranked AS (
    SELECT *, row_number() OVER (PARTITION BY y ORDER BY v DESC) AS k
    FROM yearly
    WHERE n >= 12
)
SELECT y, series_name, round(v, 1)
FROM ranked
WHERE k = 1
ORDER BY y
