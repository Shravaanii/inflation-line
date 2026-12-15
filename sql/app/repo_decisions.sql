-- Every RBI repo rate change since 2014
SELECT date, repo_rate, change_bps, note
FROM repo_decisions
ORDER BY date
