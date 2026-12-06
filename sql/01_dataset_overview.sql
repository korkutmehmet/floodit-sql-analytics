-- 01_dataset_overview.sql
-- Size and time range of the full dataset
SELECT
  COUNT(*)                        AS total_events,
  COUNT(user_pseudo_id)           AS events_with_user_id,
  COUNT(DISTINCT user_pseudo_id)  AS total_users,
  COUNT(DISTINCT event_date)      AS total_days,
  MIN(event_date)                 AS first_day,
  MAX(event_date)                 AS last_day
FROM `firebase-public-project.analytics_153293282.events_*`;
