-- Is this table in the database? (used to hide chapters whose data is missing)
SELECT 1
FROM information_schema.tables
WHERE table_name = '{name}'
