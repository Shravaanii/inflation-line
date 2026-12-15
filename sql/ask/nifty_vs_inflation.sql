-- Nifty 50 yearly return against that year's average inflation, newest first
SELECT year,
       round(return_pct, 1)        AS nifty_return_pct,
       avg_inflation,
       round(beat_inflation_by, 1) AS beat_inflation_by
FROM nifty_vs_inflation
ORDER BY year DESC
