-- What is adding to inflation in the latest month
SELECT division, round(weight, 2) AS weight, round(yoy, 2) AS inflation_pct, round(contribution_pts, 2) AS points_added
FROM divisions_latest
