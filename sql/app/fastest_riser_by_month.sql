-- For each month of the detailed old series: the subgroup rising fastest, and core inflation
WITH ranked AS (
    SELECT date, series_name, yoy,
           row_number() OVER (PARTITION BY date ORDER BY yoy DESC) AS k
    FROM subgroup_yoy
)
SELECT r.date, r.series_name, r.yoy, i.core_yoy
FROM ranked r
JOIN indicators i ON i.date = r.date
WHERE k = 1
ORDER BY r.date
