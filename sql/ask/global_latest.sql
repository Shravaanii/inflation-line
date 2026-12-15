SELECT country, round(yoy, 2) AS inflation_pct, target, round(gap_to_target, 2) AS gap
FROM global_latest
ORDER BY gap DESC
