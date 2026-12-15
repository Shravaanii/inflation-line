-- RBI repo rate decisions, newest first ({where} is empty or a year filter)
SELECT strftime(date, '%d %b %Y') AS decided_on, repo_rate, change_bps, note
FROM repo_decisions
{where}
ORDER BY date DESC
