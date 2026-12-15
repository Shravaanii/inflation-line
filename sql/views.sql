-- Views created by run_pipeline.py after all tables are written.

-- Latest month of the old-series subgroups
CREATE VIEW subgroup_latest AS
SELECT *
FROM subgroup_yoy
WHERE date = (SELECT max(date) FROM subgroup_yoy);

-- One row per year: average, highest and lowest monthly inflation
CREATE VIEW yearly_inflation AS
SELECT year(date)                 AS year,
       round(avg(headline_yoy), 2) AS avg_inflation,
       round(avg(food_yoy), 2)     AS avg_food,
       round(max(headline_yoy), 2) AS highest_month,
       round(min(headline_yoy), 2) AS lowest_month,
       count(*)                    AS months
FROM headline
GROUP BY 1;

-- The new-series divisions in the latest month, biggest contributors first
CREATE VIEW divisions_latest AS
SELECT division, weight, yoy, contribution_pts
FROM divisions_2026
WHERE date = (SELECT max(date) FROM divisions_2026)
ORDER BY contribution_pts DESC;

-- Nifty return against that year's average inflation
CREATE VIEW nifty_vs_inflation AS
SELECT n.year, n.return_pct, y.avg_inflation, n.return_pct - y.avg_inflation AS beat_inflation_by, n.partial
FROM nifty_yearly n
JOIN yearly_inflation y ON y.year = n.year;
