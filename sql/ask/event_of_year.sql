-- The turning-point story that happened in a given year
SELECT name, headline, what, why, rbi, numbers
FROM events
WHERE month LIKE '{year}%'
   OR (month = 'LATEST' AND '{year}' = (SELECT strftime(max(date), '%Y') FROM headline))
