-- Average yearly Nifty return over full years
SELECT round(avg(return_pct), 1)
FROM nifty_yearly
WHERE NOT partial
