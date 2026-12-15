-- One division's inflation and contribution, each month of 2026
SELECT strftime(date, '%b %Y')   AS month,
       round(yoy, 2)              AS inflation_pct,
       round(contribution_pts, 2) AS points_added
FROM divisions_2026
WHERE division LIKE '{division}%'
ORDER BY date
