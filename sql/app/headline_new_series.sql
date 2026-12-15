-- Headline inflation in the new base-2024 series
SELECT date, headline_yoy
FROM headline
WHERE series = 'base 2024'
