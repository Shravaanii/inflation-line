-- One continuous price index (old series joined to the new one in Jan 2025), for price levels
SELECT date, linked_index
FROM headline
WHERE linked_index IS NOT NULL
ORDER BY date
