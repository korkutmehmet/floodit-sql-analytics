-- 05_daily_volume.sql  (Day 2)
-- Events and users per day. Tests the Day 1 hypothesis that the public sample
-- is fixed at ~50,000 events/day (5,700,000 / 114).
SELECT
  PARSE_DATE('%Y%m%d', event_date)   AS activity_date,   -- STRING 'YYYYMMDD' -> DATE
  COUNT(*)                           AS events,
  COUNT(DISTINCT user_pseudo_id)     AS users
FROM `firebase-public-project.analytics_153293282.events_*`
GROUP BY activity_date
ORDER BY activity_date;
