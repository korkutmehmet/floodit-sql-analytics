-- sql/03_validate_row_counts.sql
-- Cross-check Query 1 against table metadata
SELECT
  COUNT(*)                                   AS n_tables,
  SUM(row_count)                             AS total_rows,
  ROUND(SUM(size_bytes) / POW(1024, 2), 1)   AS total_mb
FROM `firebase-public-project.analytics_153293282.__TABLES__`
WHERE table_id LIKE 'events_%';