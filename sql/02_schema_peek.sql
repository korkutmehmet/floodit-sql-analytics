-- 02_schema_peek.sql
-- One day only: LIMIT does NOT reduce bytes scanned, choosing one table does
SELECT
  event_date,
  event_timestamp,      -- microseconds since epoch (INT64)
  event_name,
  user_pseudo_id,
  platform,
  geo.country,          -- STRUCT: like an embedded Mongo document
  device.category,
  event_params          -- ARRAY of STRUCTs: like an array of subdocuments
FROM `firebase-public-project.analytics_153293282.events_20181003`
LIMIT 10;
